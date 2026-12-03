"""faster-whisper — local, offline Whisper transcription through the ``speech`` runtime.

The engine runs out of process in the add-on-managed venv (ADR-005; see
:mod:`omnia.core.runtime.speech.sidecar`), behind an OpenAI-shaped
``/v1/audio/transcriptions`` endpoint of our own. So this provider is
:class:`OpenAICompatibleSTT` pointed at that local server — the shape viet-tts and kokoro have
on the TTS side — plus the fields the local server reads: which pinned model to load, and the
device/precision to run it at. Where the model lives and how it is verified is the server's
business (ADR-029); this side never sends a repository, a revision or a path.

``requires_api`` is False: nothing leaves the machine, and there is no key.
"""

from __future__ import annotations

from typing import Any, Optional

from omnia.core.i18n import Text, t
from omnia.core.network.http import HttpClient
from omnia.core.providers.errors import ProviderError
from omnia.core.providers.stt.base import Transcript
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

    def transcribe(
        self, audio: bytes, *, mime: str = "audio/wav", language: str = ""
    ) -> Transcript:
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
        return super().transcribe(audio, mime=mime, language=language)

    def _extra_fields(self) -> dict[str, str]:
        return {"device": self._device, "compute_type": self._compute_type}
