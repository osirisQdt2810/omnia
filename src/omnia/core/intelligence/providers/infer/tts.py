"""``InferTTSProvider``: text-to-speech over an omnia-infer-compatible endpoint's ``/v1/audio/speech``.

Replaces the 0.5 local engines (piper/kokoro/viet-tts, §5.1) for every endpoint of the user's own
(``custom:<label>``): the model that used to run inside Omnia now runs in omnia-infer, reached
over HTTP like any other endpoint (D1-D3). Registered as ``"infer"``
(:func:`~omnia.core.intelligence.providers.tts.registry.register_tts`); :meth:`~omnia.core.intelligence.providers.hub.
provider_configs.ProviderConfigs.tts_config` builds this config for any ``custom:<label>`` TTS
choice (ADR-071).
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any, ClassVar, Optional

from omnia.core.intelligence.providers.errors import ProviderError
from omnia.core.intelligence.providers.infer.client_factory import InferClientFactory
from omnia.core.intelligence.providers.tts import speed as tts_speed
from omnia.core.intelligence.providers.tts.contract import TTSProvider, TTSVoice
from omnia.core.intelligence.providers.tts.registry import register_tts
from omnia.core.intelligence.providers.tts.speed import NORMAL
from omnia.core.language.i18n import Text
from omnia.core.system.network.transport import HttpClient

#: Said when neither the choice nor the endpoint's card names a TTS model.
_NO_MODEL = Text(
    "This endpoint has no sound (TTS) model chosen: choose one in AI settings → Sound, or "
    "on its card in 🔑 Keys.",
    "Endpoint này chưa chọn model giọng đọc (TTS): hãy chọn trong Cài đặt AI → Âm thanh, hoặc "
    "trên thẻ của nó trong 🔑 Key.",
)


@register_tts("infer")
class InferTTSProvider(TTSProvider):
    """Synthesises through an endpoint's ``/v1/audio/speech``; voices from ``/v1/audio/voices``."""

    name = "infer"
    #: The one format every omnia-infer voice answers in: its engines encode ``wav`` (and raw
    #: ``pcm``) with the stdlib, and ``mp3``/``opus``/``flac``/``aac`` only when the model's
    #: runtime installed ``av``, which Kokoro's does not (a 500 for ``mp3``). Stored as ``.wav``,
    #: like the 0.5 local voices it replaces; cloze audio splices it without the codec runtime.
    audio_ext = "wav"
    #: Never shown bare (a stored choice always names an endpoint, ``custom:<label>``): kept
    #: so the registry's own name resolves to something readable, same as every other provider.
    display_names: ClassVar[Mapping[str, str]] = {
        "infer": "omnia-infer"
    }  # i18n: keep (a name)
    #: None: an endpoint's voices are whatever its own ``/v1/audio/voices`` answers for the
    #: model picked on its card (:meth:`voices`); there is no list to seed a picker with.
    CURATED_VOICES: ClassVar[list[TTSVoice]] = []

    def __init__(
        self, config: Mapping[str, Any], factory: Optional[InferClientFactory] = None
    ) -> None:
        self._config = dict(config)
        self._factory = factory or InferClientFactory()

    @classmethod
    def from_config(
        cls, config: dict[str, Any], http: Optional[HttpClient] = None
    ) -> InferTTSProvider:
        return cls(config, InferClientFactory(http))

    def synthesize(
        self,
        text: str,
        *,
        lang: Optional[str] = None,
        voice: Optional[str] = None,
        speed: float = NORMAL,
    ) -> bytes:
        from omnia.core.intelligence.providers.infer.contract import (
            InferError,
            SpeechRequest,
        )

        model = str(self._config.get("model", "") or "")
        if not model:
            raise ProviderError(_NO_MODEL)
        # A translated 0.5 engine's model may speak one voice only (``fixed_voice``, a piper
        # voice being a model of its own); else the caller's voice, else the configured one.
        voice = (
            str(self._config.get("fixed_voice", "") or "")
            or voice
            or str(self._config.get("voice", "") or "")
        )
        request = SpeechRequest(
            model=model,
            input=text,
            voice=voice or "",
            response_format=self.audio_ext,
            speed=NORMAL if tts_speed.is_normal(speed) else tts_speed.clamp(speed),
        )
        client = self._factory.client(self._config)
        try:
            audio: bytes = client.speak(request)
            return audio
        except InferError as exc:
            from omnia.core.system.native_runtimes.omnia_infer.report import (
                not_installed_text,
                refusal_text,
            )

            if exc.code in ("model_not_installed", "unknown_model"):
                raise ProviderError(
                    not_installed_text(model), status_code=exc.status
                ) from exc
            # Omnia's words for the code, never the server's sentence (D6).
            raise ProviderError(refusal_text(exc.code), status_code=exc.status) from exc

    def voices(self) -> list[TTSVoice]:
        """This endpoint's voices for its configured model, from ``/v1/audio/voices``.

        A model the endpoint has not answered for yet (not chosen, or it cannot be reached)
        gives an empty list rather than raising — a voice picker then falls back to its own
        curated seed (:meth:`TTSProvider.list_voices`).
        """
        from omnia.core.intelligence.providers.infer.contract import InferError

        model = str(self._config.get("model", "") or "")
        if not model:
            return []
        try:
            listed = self._factory.client(self._config).voices(model)
        except (InferError, ProviderError):
            return []
        fallback = (
            self._model_language(listed.model)
            if any(not voice.language for voice in listed.voices)
            else ""
        )
        voices = []
        for voice in listed.voices:
            language = voice.language or fallback
            voices.append(
                TTSVoice(
                    "infer",
                    voice.id,
                    language,
                    voice.name or voice.id,
                    voice.gender,
                    listed.model,
                    self.iso_code(language),
                )
            )
        return voices

    def _model_language(self, model: str) -> str:
        """The model's own language (``/admin/models/{id}``, readable with any key): what a
        voice that names none speaks (Kokoro's English voices); "" when it cannot be read.
        Asked through :class:`InferAdmin`, so an older omnia-infer, or a server that is not
        one, is never sent an ``/admin`` request (its ``/health`` says so first).
        """
        from omnia.core.intelligence.providers.infer.admin import InferAdmin

        try:
            listed = InferAdmin(factory=self._factory).model(self._config, model)
        except ProviderError:
            return ""
        language: str = listed.language
        return language

    @staticmethod
    def iso_code(language: str) -> str:
        """``language`` as the ISO 639-1 code the Auto-detect map groups by: ``vi_VN`` and
        ``en-US`` read ``vi`` and ``en``; "" stays ""."""
        return language.strip().replace("_", "-").split("-")[0].lower()
