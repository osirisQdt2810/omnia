"""faster-whisper — local, offline Whisper transcription through the ``speech`` sidecar.

The engine runs out of process in the add-on-managed venv (ADR-005, see
:mod:`omnia.core.providers.stt.speech_sidecar`), behind an OpenAI-shaped
``/v1/audio/transcriptions`` endpoint of our own. So this provider is
:class:`OpenAICompatibleSTT` pointed at that local server — the same shape as viet-tts on the
TTS side — plus the fields the local server needs: which pinned model to load, where to keep
it, and the device/precision to run it at.

``requires_api`` is False: nothing leaves the machine, and there is no key.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Optional

from omnia.core.network.http import HttpClient
from omnia.core.providers.errors import ProviderError
from omnia.core.providers.stt.base import Transcript
from omnia.core.providers.stt.openai_compatible import OpenAICompatibleSTT
from omnia.core.providers.stt.registry import register_stt
from omnia.core.providers.stt.speech_sidecar import (
    WHISPER_MODELS,
    PinnedModel,
    SpeechSidecar,
)

DEFAULT_MODEL = "small.en"
#: CTranslate2 has no Metal backend, so Apple Silicon runs the CPU path like everything else;
#: int8 is its fastest CPU precision at a negligible accuracy cost.
DEFAULT_DEVICE = "cpu"
DEFAULT_COMPUTE_TYPE = "int8"


@register_stt("faster_whisper")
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
        pinned = WHISPER_MODELS.get(self._model)
        if pinned is None or pinned.is_cached(self._cache_dir()):
            return ""
        return f"the speech model {self._model} (~{pinned.size_mb} MB)"

    def transcribe(
        self, audio: bytes, *, mime: str = "audio/wav", language: str = ""
    ) -> Transcript:
        self._pinned()  # an unknown size fails before the server is started
        self._base_url = self._sidecar.base_url()
        return super().transcribe(audio, mime=mime, language=language)

    def _extra_fields(self) -> dict[str, str]:
        return {
            "device": self._device,
            "compute_type": self._compute_type,
            **self._pinned().request_fields(self._cache_dir()),
        }

    def _pinned(self) -> PinnedModel:
        pinned = WHISPER_MODELS.get(self._model)
        if pinned is None:
            raise ProviderError(
                f"Unknown local speech model {self._model!r}; choose one of "
                f"{', '.join(WHISPER_MODELS)}."
            )
        return pinned

    def _cache_dir(self) -> Path:
        return self._sidecar.models_dir / "whisper"
