"""faster-whisper — local, offline Whisper transcription through the ``speech`` runtime.

The engine runs out of process in the add-on-managed venv (ADR-005; see
:mod:`omnia.core.runtime.speech.sidecar`), behind an OpenAI-shaped
``/v1/audio/transcriptions`` endpoint of our own. So this provider is
:class:`OpenAICompatibleSTT` pointed at that local server — the shape viet-tts and kokoro have
on the TTS side — plus the fields the local server reads: which pinned model to load, and the
device/precision to run it at. Where the model lives and how it is verified is the server's
business (ADR-029); this side never sends a repository, a revision or a path.

``requires_api`` is False: nothing leaves the machine, and there is no key.

Its words with timing and probability come the way any OpenAI-compatible server gives them
(``verbose_json`` with word timestamps; :meth:`OpenAICompatibleSTT.transcribe_detailed`): our
server answers that request with each word's probability too.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any, ClassVar, Optional

from omnia.core.i18n import Text, t
from omnia.core.network.http import HttpClient
from omnia.core.providers.base import BUILTIN
from omnia.core.providers.errors import ProviderError
from omnia.core.providers.stt.base import DetailedTranscript, Transcript
from omnia.core.providers.stt.openai_compatible import OpenAICompatibleSTT
from omnia.core.providers.stt.registry import register_stt
from omnia.core.runtime.speech.sidecar import (
    SpeechSidecar,
    local_model_names,
    local_model_size_mb,
)

DEFAULT_MODEL = "small.en"
#: CTranslate2 has no Metal backend, so Apple Silicon runs the CPU path like everything else;
#: int8 is its fastest CPU precision at a negligible accuracy cost.
DEFAULT_DEVICE = "cpu"
DEFAULT_COMPUTE_TYPE = "int8"
#: The local model sizes, smallest first: what a settings picker offers.
LOCAL_STT_MODELS: tuple[str, ...] = local_model_names()
#: The engine that runs on this computer, registered under this name: the one provider whose
#: model is a size picked from :data:`LOCAL_STT_MODELS` (every other one names its own ids).
LOCAL_STT_PROVIDER = "faster_whisper"
#: Each local size's next one up, in its own family: an English-only model stays English-only
#: (better at English for its size) until medium.en, past which no ``.en`` model exists.
_NEXT_SIZE_UP = {
    "tiny": "base",
    "tiny.en": "base.en",
    "base": "small",
    "base.en": "small.en",
    "small": "medium",
    "small.en": "medium.en",
    "medium": "large-v3",
    "medium.en": "large-v3",
}


@register_stt(LOCAL_STT_PROVIDER)
class FasterWhisperSTT(OpenAICompatibleSTT):
    """Whisper on the learner's own machine (CTranslate2, CPU int8 by default)."""

    name = "faster_whisper"
    display_names: ClassVar[Mapping[str, str]] = {
        "faster_whisper": "faster-whisper",  # i18n: keep (a name)
    }
    requires_api = False
    locality = BUILTIN
    offered_models = LOCAL_STT_MODELS
    # The local engine runs on the processor (int8) unless [stt.faster_whisper] says otherwise.
    runs_on = "CPU"

    def __init__(
        self,
        model: str = DEFAULT_MODEL,
        device: str = DEFAULT_DEVICE,
        compute_type: str = DEFAULT_COMPUTE_TYPE,
        http: Optional[HttpClient] = None,
        sidecar: Optional[SpeechSidecar] = None,
    ) -> None:
        self._sidecar = sidecar or SpeechSidecar(http=http)
        # The loopback server needs no key; the parent class requires a non-empty one.
        super().__init__(
            api_key="local",
            base_url="",
            model=model or DEFAULT_MODEL,
            http=self._sidecar.http,
        )
        self._device = device or DEFAULT_DEVICE
        self._compute_type = compute_type or DEFAULT_COMPUTE_TYPE

    @classmethod
    def from_config(
        cls, config: dict[str, Any], http: Optional[HttpClient] = None
    ) -> FasterWhisperSTT:
        # The hub's ``http`` is the throttled remote client with a 60 s budget; a first use
        # that downloads the model needs far longer, so the sidecar brings its own client.
        return cls(
            model=str(config.get("model") or DEFAULT_MODEL),
            device=str(config.get("device") or DEFAULT_DEVICE),
            compute_type=str(config.get("compute_type") or DEFAULT_COMPUTE_TYPE),
        )

    def pending_download(self) -> str:
        if self._model not in local_model_names() or self._sidecar.is_cached(
            self._model
        ):
            return ""
        size = local_model_size_mb(self._model)
        return t(
            "the speech model {model} (~{size} MB)",
            "model giọng nói {model} (~{size} MB)",
            model=self._model,
            size=size,
        )

    @staticmethod
    def next_size_up(model: str) -> str:
        """The local size a re-check should try after ``model`` (``""``: none is larger)."""
        return _NEXT_SIZE_UP.get(model, "")

    def transcribe(
        self, audio: bytes, *, mime: str = "audio/wav", language: str = ""
    ) -> Transcript:
        self._start_server()
        return super().transcribe(audio, mime=mime, language=language)

    def transcribe_detailed(
        self, audio: bytes, *, mime: str = "audio/wav", language: str = ""
    ) -> DetailedTranscript:
        self._start_server()
        return super().transcribe_detailed(audio, mime=mime, language=language)

    def _start_server(self) -> None:
        """Check the size, then point the request at the running server (started if need be)."""
        if self._model not in local_model_names():
            # Before the server starts: an unknown size is a settings mistake, not a download.
            raise ProviderError(
                Text(
                    "Unknown local speech model {model}; choose one of {names}.",
                    "Không có model giọng nói trên máy tên {model}; hãy chọn một trong "
                    "{names}.",
                ).format(model=repr(self._model), names=", ".join(local_model_names()))
            )
        self._base_url = self._sidecar.base_url()

    def _extra_fields(self) -> dict[str, str]:
        return {"device": self._device, "compute_type": self._compute_type}
