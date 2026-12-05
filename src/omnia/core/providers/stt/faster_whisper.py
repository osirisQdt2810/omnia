"""faster-whisper — local, offline Whisper transcription through the ``speech`` runtime.

The engine runs out of process in the add-on-managed venv (ADR-005; see
:mod:`omnia.core.runtime.speech.sidecar`), behind an OpenAI-shaped
``/v1/audio/transcriptions`` endpoint of our own. So this provider is
:class:`OpenAICompatibleSTT` pointed at that local server — the shape viet-tts and kokoro have
on the TTS side — plus the fields the local server reads: which pinned model to load, and the
device/precision to run it at. Where the model lives and how it is verified is the server's
business (ADR-029); this side never sends a repository, a revision or a path.

``requires_api`` is False: nothing leaves the machine, and there is no key.

:meth:`FasterWhisperSTT.transcribe_detailed` asks the same server for each word's timing and
probability (``word_timestamps``, a field only our server reads); an older server that ignores
it answers without words, and the transcript is split on spaces instead.
"""

from __future__ import annotations

from typing import Any, Optional

from omnia.core.i18n import Text, t
from omnia.core.network.http import HttpClient
from omnia.core.providers.errors import ProviderError
from omnia.core.providers.stt.base import DetailedTranscript, TimedWord, Transcript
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
    requires_api = False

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
        response = self._post(audio, mime, language, {"word_timestamps": "true"})
        return self._detailed(response, self._parse(response, language), self._model)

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

    @staticmethod
    def _detailed(
        response: dict[str, Any], transcript: Transcript, model: str
    ) -> DetailedTranscript:
        """Read the server's ``words``; an older server sends none, and the text is split."""
        rows = response.get("words")
        if not isinstance(rows, list):
            return DetailedTranscript.from_transcript(transcript, model)
        words = tuple(
            TimedWord(
                str(row["word"]).strip(),
                _seconds(row.get("start")),
                _seconds(row.get("end")),
                _probability(row.get("probability")),
            )
            for row in rows
            if isinstance(row, dict) and str(row.get("word") or "").strip()
        )
        return DetailedTranscript(
            text=transcript.text,
            words=words,
            confidence=transcript.confidence,
            language=transcript.language,
            model=str(response.get("model") or model),
            duration=_seconds(response.get("duration")),
        )

    def _extra_fields(self) -> dict[str, str]:
        return {"device": self._device, "compute_type": self._compute_type}


def _seconds(value: Any) -> Optional[float]:
    """A time in seconds from the reply, or None when it is not a number."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return float(value) if value >= 0 else None


def _probability(value: Any) -> Optional[float]:
    """A probability from the reply, held to 0-1, or None when it is not a number."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return min(1.0, max(0.0, float(value)))
