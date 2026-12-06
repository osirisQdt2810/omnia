"""Kokoro-82M — open-weight (Apache-2.0) English neural TTS, run locally (MP3 output).

Kokoro (``hexgrad/Kokoro-82M``) is a small PyTorch model with American and British English
voices. PyTorch can neither be vendored nor installed into Anki's interpreter, so per ADR-005
it runs in an add-on-managed sidecar venv: an opt-in toggle in AI settings → Native
runtimes installs ``kokoro`` + ``misaki[en]`` (+ ``av`` for the MP3 encode) there, and
``synthesize`` asks the :class:`NativeRuntimeManager` to start/reuse
:mod:`omnia.core.providers.tts.local.kokoro_server` — a localhost server speaking the OpenAI
``/v1/audio/speech`` shape. torch and kokoro are never imported into Anki's process.

The request is therefore the existing :class:`OpenAICompatibleTTS` request, sent through the
shared :class:`ManagedServerTTS` flow (start/reuse the sidecar, then speak). This class adds
the Kokoro voices, the first-use wait, and two fields only that server reads (the accent's
``lang_code`` and the torch ``device``) through the base's :meth:`_extra_payload` hook.

**One request at a time.** The server runs one inference at a time, so this class holds a
process-wide gate around every local request, and gives each one a timeout that grows with the
text and is never retried: a timed-out POST re-sent to a server still working on it would only
add a second copy of the same work to its queue.

**Remote mode.** With ``base_url`` set, nothing is started: the same request goes to that
server instead (e.g. a Kokoro-FastAPI instance on another machine), without the two private
fields. The plain ``openai_compatible`` provider can reach such a server too (``model`` =
``kokoro``), but its picker offers OpenAI's voice names; this provider's picker and its
``random:en`` choice offer Kokoro's.

**Weights (ADR-015).** The ~330 MB of weights are inert data the server fetches into
``user_files`` on first use, pinned by revision, size and SHA-256 (see ``kokoro_server``). The
runtime check runs first — :meth:`NativeRuntimeManager.ensure_running` refuses a runtime that
is not installed before anything is fetched — and the wait is reported in, and cancellable
from, the progress dialog the interactive paths already show.
"""

from __future__ import annotations

import sys
import threading
import time
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Any, ClassVar, Optional

import omnia.core
from omnia.core.i18n import Text
from omnia.core.network.http import HttpClient, RetryPolicy, UrllibHttpClient
from omnia.core.network.pinned_download import DownloadFeedback
from omnia.core.network.progress_feedback import AnkiProgressFeedback
from omnia.core.providers.base import BUILTIN
from omnia.core.providers.errors import ProviderError
from omnia.core.providers.tts.base import TTSVoice
from omnia.core.providers.tts.local.kokoro_server import VOICE_FILES
from omnia.core.providers.tts.local.managed_server import ManagedServerTTS
from omnia.core.providers.tts.registry import register_tts
from omnia.core.providers.tts.speed import NORMAL
from omnia.core.runtime.native_runtime import (
    NativeRuntimeManager,
    NativeRuntimeSpec,
    register_native_runtime,
)

_DEFAULT_VOICE = "af_heart"  # the voice Kokoro's own model card grades highest
_MODEL = "kokoro"  # what Kokoro-FastAPI expects; our own server ignores it
#: The torch devices the server understands. Anything else is read as ``auto`` (ADR-010: an
#: unknown stored value is neutralised where it is used, never rewritten).
DEVICES: tuple[str, ...] = ("auto", "cpu", "cuda", "mps")
#: Voice-id prefix → Kokoro ``lang_code``: ``a``f/``a``m are American, ``b``f/``b``m British.
_LANG_CODES: dict[str, str] = {"a": "a", "b": "b"}

# How long a synthesis waits for a first-use weights download before giving up, and how often
# it asks the server how far it has got. Long, because the alternative to waiting is failing a
# download that is still making progress; the progress dialog's Cancel is the way out.
_READY_TIMEOUT = 1800.0
_READY_POLL_INTERVAL = 1.0

# A local request's timeout: a floor that covers loading the model onto its device, plus time
# per character for a slow CPU. Measured on an M-series CPU: 1610 characters (92 s of speech)
# took 13 s, i.e. ~0.008 s/char; 0.25 s/char is ~30x that, for an old laptop under load.
_LOCAL_TIMEOUT_FLOOR = 120
_LOCAL_TIMEOUT_PER_CHAR = 0.25
_NO_RETRY = RetryPolicy(max_attempts=1)

_SERVER_SCRIPT = Path(__file__).with_name("kokoro_server.py")
#: The add-on's one MP3 encoder (``omnia.core.audio.sidecar_cli``), handed to the server so it
#: does not grow a second one. Found from ``omnia.core``'s folder rather than by climbing from
#: this file, whose depth changes when it moves; ``omnia.core.audio`` itself is not imported.
_CODEC_SCRIPT = Path(omnia.core.__file__).resolve().parent / "audio" / "sidecar_cli.py"
#: spaCy's English model, which misaki's G2P loads. Installed here, with the runtime: left
#: out, misaki would ``pip install`` it itself on the first synthesis (ADR-015).
_SPACY_MODEL = (
    "en_core_web_sm @ https://github.com/explosion/spacy-models/releases/download/"
    "en_core_web_sm-3.8.0/en_core_web_sm-3.8.0-py3-none-any.whl"
)


def _size_hint(platform: str) -> str:
    """The install size to show next to the toggle, which PyTorch makes per-platform.

    PyPI's Linux torch is the CUDA build (several GB of NVIDIA libraries, needed or not); the
    macOS and Windows wheels are CPU-only and far smaller. Measured on macOS: 1.2 GB.
    """
    if platform.startswith("linux"):
        return Text("~6 GB (PyTorch with CUDA)", "~6 GB (PyTorch kèm CUDA)")
    return "~1.5 GB"


# The managed-venv spec (ADR-005): a persistent localhost server (port picked per launch), so
# the model loads once per Anki session rather than once per note.
SPEC: NativeRuntimeSpec = register_native_runtime(
    NativeRuntimeSpec(
        name="kokoro",
        section="tts",
        label=Text(
            "Kokoro (English neural, local)", "Kokoro (giọng Anh neural, chạy trên máy)"
        ),
        pip_packages=(
            # Pinned: the server script is written against this kokoro/misaki API.
            "kokoro==0.9.4",
            "misaki[en]==0.9.4",
            _SPACY_MODEL,
            "av",
            # The server passes hf_hub_download(revision=, cache_dir=); keep the major it
            # was written against.
            "huggingface_hub<3",
            # PyTorch's last Intel-Mac build (2.2) was compiled against NumPy 1.x.
            "numpy<2; sys_platform == 'darwin' and platform_machine == 'x86_64'",
        ),
        # kokoro declares Python >=3.10,<3.13; without the ceiling the bootstrap would pick a
        # 3.13 and pip would refuse the package.
        min_python=(3, 10),
        max_python=(3, 13),
        mode="server",
        size_hint=_size_hint(sys.platform),
        server_argv=(
            "{python}",
            # Isolated: no PYTHON* variables, no user site, and NOT the script's own folder on
            # sys.path — that folder holds the provider module ``kokoro.py``, which would
            # otherwise shadow the kokoro package.
            "-I",
            str(_SERVER_SCRIPT),
            "--host",
            "{host}",
            "--port",
            "{port}",
            "--codec",
            str(_CODEC_SCRIPT),
            # Exit when Anki does, however it ends (the manager holds the other end of stdin).
            "--exit-with-stdin",
        ),
    )
)


def kokoro_lang_code(voice: str) -> str:
    """Return the Kokoro ``lang_code`` a voice id speaks with (``"a"`` or ``"b"``).

    Raises:
        ProviderError: For a voice outside the English sets the managed runtime installs.
    """
    code = _LANG_CODES.get(voice[:1])
    if code is None:
        raise ProviderError(
            Text(
                "Kokoro voice {voice} is not an English voice. Omnia's Kokoro speaks American "
                "(af_*/am_*) and British (bf_*/bm_*) English; pick one in the voice picker.",
                "Giọng Kokoro {voice} không phải giọng tiếng Anh. Kokoro của Omnia nói tiếng "
                "Anh Mỹ (af_*/am_*) và Anh Anh (bf_*/bm_*); hãy chọn một giọng trong ô chọn "
                "giọng.",
            ).format(voice=repr(voice))
        )
    return code


def _voice(voice: str, name: str, gender: str) -> TTSVoice:
    accent = "American" if voice.startswith("a") else "British"
    return TTSVoice("kokoro", voice, f"English ({accent})", name, gender, "", "en")


@register_tts("kokoro")
class KokoroTTS(ManagedServerTTS):
    """Kokoro-82M via the managed local server (or a remote one at ``base_url``), MP3."""

    name = "kokoro"
    display_names: ClassVar[Mapping[str, str]] = {
        "kokoro": "Kokoro",  # i18n: keep (a name)
    }
    audio_ext = "mp3"
    requires_api = False  # local open-weight model, no cloud key
    locality = BUILTIN
    SPEC = SPEC
    SERVER_LABEL = "Kokoro"
    REQUEST_GATE = threading.Lock()
    # Kokoro's better-graded English voices (its VOICES.md). The server accepts every English
    # voice; these are the ones offered, and the pool a "Random voice (English)" picks from.
    CURATED_VOICES: ClassVar[list[TTSVoice]] = [
        _voice("af_heart", "Heart", "Female"),
        _voice("af_bella", "Bella", "Female"),
        _voice("af_nicole", "Nicole", "Female"),
        _voice("af_sarah", "Sarah", "Female"),
        _voice("am_michael", "Michael", "Male"),
        _voice("am_fenrir", "Fenrir", "Male"),
        _voice("am_puck", "Puck", "Male"),
        _voice("am_adam", "Adam", "Male"),
        _voice("bf_emma", "Emma", "Female"),
        _voice("bf_isabella", "Isabella", "Female"),
        _voice("bm_george", "George", "Male"),
        _voice("bm_fable", "Fable", "Male"),
        _voice("bm_lewis", "Lewis", "Male"),
    ]

    def __init__(
        self,
        voice: str = "",
        device: str = "auto",
        base_url: str = "",
        http: Optional[HttpClient] = None,
        manager: Optional[NativeRuntimeManager] = None,
        feedback: Optional[DownloadFeedback] = None,
        sleep: Callable[[float], None] = time.sleep,
        clock: Callable[[], float] = time.monotonic,
        server_http: Optional[HttpClient] = None,
    ) -> None:
        """Initialise the provider. Pure construction: nothing is started or fetched.

        Args:
            voice: Default voice id; empty means ``af_heart``.
            device: ``auto``/``cpu``/``cuda``/``mps`` for the local server.
            base_url: A remote OpenAI-compatible Kokoro server; empty runs the managed one.
            http: HTTP client for the remote server.
            manager: Native runtime manager (injected by tests; default: the process one).
            feedback: Where the first-use download reports progress and reads Cancel.
            sleep: Pause between readiness polls (injected by tests).
            clock: Monotonic clock for the readiness deadline (injected by tests).
            server_http: Transport for the managed server (injected by tests). By default
                each request gets a no-retry client whose timeout grows with the text.
        """
        remote = base_url.strip()
        # The client wants a non-empty key; neither server checks one.
        super().__init__(
            managed=not remote,
            manager=manager,
            api_key="kokoro",
            base_url=remote,
            model=_MODEL,
            voice=voice or _DEFAULT_VOICE,
            http=http,
            response_format="mp3",
        )
        self._device = device if device in DEVICES else "auto"
        self._feedback = feedback or AnkiProgressFeedback()
        self._sleep = sleep
        self._clock = clock
        self._fixed_server_http = server_http

    @classmethod
    def from_config(
        cls, config: dict[str, Any], http: Optional[HttpClient] = None
    ) -> KokoroTTS:
        return cls(
            voice=config.get("voice", ""),
            device=config.get("device", "auto"),
            base_url=config.get("base_url", ""),
            http=http,
        )

    def synthesize(
        self,
        text: str,
        *,
        lang: Optional[str] = None,
        voice: Optional[str] = None,
        speed: float = NORMAL,
    ) -> bytes:
        if self._managed:
            # Before the runtime starts or anything downloads: a voice the server would
            # refuse should cost nothing.
            self._require_known_voice(voice or self._voice)
        return super().synthesize(text, lang=lang, voice=voice, speed=speed)

    @staticmethod
    def _require_known_voice(voice: str) -> None:
        kokoro_lang_code(voice)  # the clearer message for a non-English voice
        if voice not in VOICE_FILES:
            raise ProviderError(
                Text(
                    "{voice} is not a Kokoro voice. Pick one in the voice picker "
                    "(American af_*/am_*, British bf_*/bm_*).",
                    "{voice} không phải giọng Kokoro. Hãy chọn một giọng trong ô chọn giọng "
                    "(Mỹ af_*/am_*, Anh bf_*/bm_*).",
                ).format(voice=repr(voice))
            )

    def _extra_payload(self, voice: str) -> dict[str, object]:
        """The accent and device the managed server needs; nothing for a remote server."""
        if not self._managed:
            return {}
        return {"lang_code": kokoro_lang_code(voice), "device": self._device}

    def _server_http(self, text: str) -> HttpClient:
        if self._fixed_server_http is not None:
            return self._fixed_server_http
        timeout = _LOCAL_TIMEOUT_FLOOR + int(_LOCAL_TIMEOUT_PER_CHAR * len(text))
        return UrllibHttpClient(timeout=timeout, retry=_NO_RETRY)

    def _after_start(self, root: str, text: str) -> None:
        """Block until the server's weights are on disk, reporting the first-use download.

        Returns at once when they already are (every call after the first). Otherwise polls
        ``/health`` and relays the byte count to the progress dialog.

        Raises:
            ProviderError: If the fetch failed (the server's message names the file), the user
                pressed Cancel, or it ran past :data:`_READY_TIMEOUT`.
        """
        http = self._server_http("")
        deadline = self._clock() + _READY_TIMEOUT
        while True:
            status = http.get_json(f"{root}/health")
            state = status.get("state")
            if state == "ready":
                return
            if state == "failed":
                raise ProviderError(
                    Text(
                        "Kokoro could not prepare its voice model: {reason}",
                        "Kokoro không chuẩn bị được model giọng: {reason}",
                    ).format(reason=status.get("message"))
                )
            if self._feedback.cancelled():
                raise ProviderError(
                    Text(
                        "Kokoro's voice model download was cancelled; it carries on in the "
                        "background and the next synthesis picks it up.",
                        "Đã hủy chờ tải model giọng Kokoro; việc tải vẫn chạy ngầm và lần đọc "
                        "kế tiếp sẽ dùng được nó.",
                    )
                )
            if self._clock() >= deadline:
                raise ProviderError(
                    Text(
                        "Kokoro's voice model is still downloading; try again in a few "
                        "minutes.",
                        "Model giọng Kokoro vẫn đang tải; hãy thử lại sau vài phút.",
                    )
                )
            done = int(status.get("done_bytes") or 0) // 1_000_000
            total = int(status.get("total_bytes") or 0) // 1_000_000
            self._feedback.report(
                Text(
                    "Kokoro: downloading its voice model, {done} of {total} MB "
                    "(first use only)…",
                    "Kokoro: đang tải model giọng, {done}/{total} MB (chỉ lần dùng đầu)…",
                ).format(done=done, total=total)
            )
            self._sleep(_READY_POLL_INTERVAL)
