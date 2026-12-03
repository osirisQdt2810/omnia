"""OpenAI-compatible speech-to-text (``POST {base_url}/audio/transcriptions``, multipart).

One protocol, many servers: OpenAI itself, Groq, and self-hosted faster-whisper / vLLM servers
all accept the same upload. As on the LLM and TTS sides, ``base_url`` ends in ``/v1`` (the
openai family's convention), so the request goes to ``{base_url}/audio/transcriptions``.
"""

from __future__ import annotations

import json
from typing import Any, Optional

from omnia.core.network.http import DEFAULT_HTTP_CLIENT, HttpClient, MultipartFile
from omnia.core.providers.errors import ProviderError
from omnia.core.providers.openai_family import (
    openai_family_base_url,
    require_base_url,
)
from omnia.core.providers.stt.base import STTProvider, Transcript, audio_filename
from omnia.core.providers.stt.registry import register_stt

_DEFAULT_MODEL = "whisper-1"


@register_stt("openai", "openai_compatible")
class OpenAICompatibleSTT(STTProvider):
    """Transcribes through any ``/audio/transcriptions`` compatible API."""

    name = "openai_compatible"

    def __init__(
        self,
        api_key: str,
        base_url: str = "https://api.openai.com/v1",
        model: str = _DEFAULT_MODEL,
        http: Optional[HttpClient] = None,
    ) -> None:
        if not api_key:
            raise ProviderError(
                "OpenAI-compatible speech-to-text requires an api_key (any text for a "
                "server of your own that does not check one)."
            )
        self._api_key = api_key
        self._base_url = base_url.rstrip("/")
        self._model = model
        self._http = http or DEFAULT_HTTP_CLIENT

    @classmethod
    def from_config(
        cls, config: dict[str, Any], http: Optional[HttpClient] = None
    ) -> OpenAICompatibleSTT:
        # Two config names share this class; the name inside the config is what picks the
        # default base URL (openai -> api.openai.com, openai_compatible -> none, must be set).
        return cls(
            api_key=str(config.get("api_key", "") or ""),
            base_url=openai_family_base_url(config),
            model=str(config.get("model") or _DEFAULT_MODEL),
            http=http,
        )

    def transcribe(
        self, audio: bytes, *, mime: str = "audio/wav", language: str = ""
    ) -> Transcript:
        if not audio:
            raise ProviderError("There is no recorded audio to transcribe.")
        fields = {"model": self._model, "response_format": "json"}
        if language:
            fields["language"] = language
        fields.update(self._extra_fields())
        try:
            response = self._http.post_multipart(
                f"{require_base_url(self._base_url)}/audio/transcriptions",
                fields,
                {"file": MultipartFile(audio_filename(mime), audio, mime)},
                headers={"Authorization": f"Bearer {self._api_key}"},
            )
        except ProviderError as exc:
            raise ProviderError(
                _server_message(str(exc)), status_code=exc.status_code
            ) from exc
        return self._parse(response, language)

    def _extra_fields(self) -> dict[str, str]:
        """Form fields a subclass adds to the standard request (none for a remote API)."""
        return {}

    @staticmethod
    def _parse(response: dict[str, Any], language: str) -> Transcript:
        """Read the ``json`` response; ``confidence`` is honoured when a server adds one."""
        text = response.get("text")
        if not isinstance(text, str):
            raise ProviderError(
                "The speech-to-text server answered without a transcript."
            )
        confidence = response.get("confidence")
        return Transcript(
            text=text,
            confidence=(
                float(confidence) if isinstance(confidence, (int, float)) else None
            ),
            language=str(response.get("language") or language or ""),
        )


def _server_message(error: str) -> str:
    """The server's own ``{"error": {"message": …}}`` out of an HTTP error, else ``error``.

    Every OpenAI-shaped server (and the local speech server) explains a refusal that way, and
    "the downloaded model does not match its pinned digest" is a sentence a learner can act
    on, where the raw ``HTTP 400 from http://127.0.0.1:…: {...}`` is not.
    """
    start = error.find("{")
    if start < 0:
        return error
    try:
        body = json.loads(error[start:])
    except ValueError:
        return error
    detail = body.get("error") if isinstance(body, dict) else None
    message = detail.get("message") if isinstance(detail, dict) else detail
    return str(message) if isinstance(message, str) and message else error
