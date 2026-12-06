"""OpenAI-compatible TTS provider (``/audio/speech``)."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any, ClassVar, Optional

from omnia.core.i18n import Text
from omnia.core.network.http import DEFAULT_HTTP_CLIENT, HttpClient
from omnia.core.providers.endpoints.openai_family import (
    openai_family_base_url,
    require_base_url,
)
from omnia.core.providers.errors import ProviderError
from omnia.core.providers.tts import speed as tts_speed
from omnia.core.providers.tts.base import TTSProvider, TTSVoice
from omnia.core.providers.tts.registry import register_tts
from omnia.core.providers.tts.speed import NORMAL

# Default base URL per config name — the openai family is ONE class under three names that
# differ only by where they point. ``from_config`` picks the URL by ``config['provider']``.


@register_tts("openai", "openrouter", "openai_compatible")
class OpenAICompatibleTTS(TTSProvider):
    """Talks to any ``/audio/speech`` compatible API (OpenAI, etc.)."""

    name = "openai_compatible"
    display_names: ClassVar[Mapping[str, str]] = {
        "openai": "OpenAI",  # i18n: keep (a name)
        "openrouter": "OpenRouter",  # i18n: keep (a name)
        "openai_compatible": "OpenAI-compatible",  # i18n: keep (a name)
    }
    audio_ext = "mp3"
    # The OpenAI TTS voices (English-labelled today). Tagged ``provider="openai"`` so the
    # Auto-detect mapping reads ``openai:alloy`` (the picker offers them under the openai name).
    CURATED_VOICES: ClassVar[list[TTSVoice]] = [
        TTSVoice(
            "openai", "alloy", "English", "Alloy", "Neutral", "gpt-4o-mini-tts", "en"
        ),
        TTSVoice("openai", "echo", "English", "Echo", "Male", "gpt-4o-mini-tts", "en"),
        TTSVoice(
            "openai", "fable", "English", "Fable", "Neutral", "gpt-4o-mini-tts", "en"
        ),
        TTSVoice("openai", "onyx", "English", "Onyx", "Male", "gpt-4o-mini-tts", "en"),
        TTSVoice(
            "openai", "nova", "English", "Nova", "Female", "gpt-4o-mini-tts", "en"
        ),
        TTSVoice(
            "openai", "shimmer", "English", "Shimmer", "Female", "gpt-4o-mini-tts", "en"
        ),
    ]

    def __init__(
        self,
        api_key: str,
        base_url: str = "https://api.openai.com/v1",
        model: str = "gpt-4o-mini-tts",
        voice: str = "alloy",
        http: Optional[HttpClient] = None,
        *,
        response_format: str = "mp3",
    ) -> None:
        if not api_key:
            raise ProviderError(
                Text(
                    "OpenAI-compatible TTS requires an api_key",
                    "TTS kiểu OpenAI-compatible cần một api_key",
                )
            )
        self._api_key = api_key
        self._base_url = base_url.rstrip("/")
        self._model = model
        self._voice = voice
        self._response_format = response_format
        self._http = http or DEFAULT_HTTP_CLIENT

    @classmethod
    def from_config(
        cls, config: dict[str, Any], http: Optional[HttpClient] = None
    ) -> OpenAICompatibleTTS:
        # This class serves three config names, so the whole config goes to the resolver: the
        # name inside it is the only thing that distinguishes an openrouter build from an
        # openai one.
        return cls(
            api_key=config.get("api_key", ""),
            base_url=openai_family_base_url(config),
            model=config.get("model") or "gpt-4o-mini-tts",
            voice=config.get("voice") or "alloy",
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
        return self._post_speech(
            text, voice=voice, speed=speed, base_url=self._base_url, http=self._http
        )

    def _post_speech(
        self,
        text: str,
        *,
        voice: Optional[str],
        speed: float,
        base_url: str,
        http: HttpClient,
    ) -> bytes:
        """POST one ``/audio/speech`` request to ``base_url`` through ``http``.

        The address and transport are parameters rather than read from ``self`` so a subclass
        that runs its own server
        (:class:`~omnia.core.providers.tts.local.managed_server.ManagedServerTTS`) can aim one
        call at the address it just started, with the transport that server needs, without
        rewriting state another thread may be reading.
        """
        payload: dict[str, object] = {
            "model": self._model,
            "input": text,
            "voice": voice or self._voice,
            "response_format": self._response_format,
        }
        if not tts_speed.is_normal(speed):
            # Sent only when it asks for something. A local OpenAI-compatible server is not
            # obliged to implement every field of the spec, and one that rejects an unknown key
            # would start failing every synthesis for a preference nobody set.
            payload["speed"] = tts_speed.clamp(speed)
        for key, value in self._extra_payload(str(payload["voice"])).items():
            # Extras may only ADD fields: the spec's own keys above are not theirs to rewrite.
            payload.setdefault(key, value)
        return http.post_json_for_bytes(
            f"{require_base_url(base_url)}/audio/speech",
            payload,
            headers={"Authorization": f"Bearer {self._api_key}"},
        )

    def _extra_payload(self, voice: str) -> dict[str, object]:
        """Request fields beyond the OpenAI spec, for a server that understands them.

        Empty here, so every OpenAI-family request stays exactly the spec's shape. A subclass
        that owns its server (kokoro's managed sidecar) adds what that server needs; one that
        might be pointed at somebody else's server must return nothing in that mode, for the
        same reason ``speed`` is only sent when asked for.

        Args:
            voice: The voice this request resolved to (the per-call one, else the default).
        """
        return {}
