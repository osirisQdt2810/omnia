"""``InferClient``: one omnia-infer endpoint's ``/v1`` surface, over an injected :class:`Transport`."""

from __future__ import annotations

from typing import Any, Iterator, Optional

from omnia_infer.client.api_paths import ApiPaths
from omnia_infer.client.codec import Codec
from omnia_infer.client.schemas.openai.chat import ChatCompletion, ChatCompletionRequest
from omnia_infer.client.schemas.openai.completions import Completion, CompletionRequest
from omnia_infer.client.schemas.openai.embeddings import EmbeddingList, EmbeddingRequest
from omnia_infer.client.schemas.openai.images import ImageList, ImageRequest
from omnia_infer.client.schemas.openai.models import ModelList, ModelObject
from omnia_infer.client.schemas.openai.speech import SpeechRequest, VoiceList
from omnia_infer.client.schemas.openai.transcription import Transcription, VerboseTranscription
from omnia_infer.client.schemas.values import MODE_HEADER, Health
from omnia_infer.client.transport import JsonExchange, Transport, UrllibTransport


class InferClient:
    """Talks one omnia-infer endpoint's ``/v1`` surface: chat, completions, embeddings, audio,
    images, and the model listing. Construction does no I/O.

    ``mode`` (``cpu``/``gpu``) goes with every request as the ``X-Omnia-Mode`` header; "" lets
    the server choose (the mode the model is loaded in, else GPU, else CPU)."""

    def __init__(self, base_url: str, api_key: str = "", *,
                transport: Optional[Transport] = None, timeout: float = 60.0,
                mode: str = "") -> None:
        self._http = JsonExchange(base_url, api_key, transport or UrllibTransport(), timeout,
                                  {MODE_HEADER: mode} if mode else None)

    # --- text ------------------------------------------------------------------------------------
    def chat(self, request: ChatCompletionRequest) -> ChatCompletion:
        return Codec.decode(ChatCompletion, self._http.post(ApiPaths.CHAT_COMPLETIONS, request))

    def stream_chat(self, request: ChatCompletionRequest) -> Iterator[bytes]:
        """Raw SSE bytes, exactly as the server sends them; decoding a
        :class:`~omnia_infer.client.schemas.openai.chat.ChatCompletionChunk` out of each
        ``data:`` line is the caller's own job (Omnia relays them to the reviewer webview)."""
        from dataclasses import replace

        return self._http.stream_post(ApiPaths.CHAT_COMPLETIONS, replace(request, stream=True))

    def complete(self, request: CompletionRequest) -> Completion:
        return Codec.decode(Completion, self._http.post(ApiPaths.COMPLETIONS, request))

    def embed(self, request: EmbeddingRequest) -> EmbeddingList:
        return Codec.decode(EmbeddingList, self._http.post(ApiPaths.EMBEDDINGS, request))

    # --- audio -----------------------------------------------------------------------------------
    def transcribe(self, model: str, audio: bytes, filename: str = "audio.wav",
                   **fields: Any) -> Transcription | VerboseTranscription:
        """``POST /v1/audio/transcriptions``: a multipart form built by hand (stdlib only)."""
        boundary = "omnia-infer-client-boundary"
        head = self._multipart_head(boundary, {"model": model, **fields}, filename)
        tail = f"\r\n--{boundary}--\r\n".encode("utf-8")
        response = self._http.raw_post(ApiPaths.AUDIO_TRANSCRIPTIONS, head + audio + tail,
                                       f"multipart/form-data; boundary={boundary}")
        data = self._http.read_json(response)
        if isinstance(data, dict) and "segments" in data:
            return Codec.decode(VerboseTranscription, data)
        return Codec.decode(Transcription, data)

    def speak(self, request: SpeechRequest) -> bytes:
        import json

        body = json.dumps(Codec.encode(request)).encode("utf-8")
        return self._http.raw_post(ApiPaths.AUDIO_SPEECH, body, "application/json").body

    def voices(self, model: str = "") -> VoiceList:
        query = f"?model={model}" if model else ""
        return Codec.decode(VoiceList, self._http.get(ApiPaths.AUDIO_VOICES + query))

    def images(self, request: ImageRequest) -> ImageList:
        return Codec.decode(ImageList, self._http.post(ApiPaths.IMAGES_GENERATIONS, request))

    # --- listing ---------------------------------------------------------------------------------
    def health(self) -> Health:
        """``GET /health``: whether the server answers, and its version (no token needed)."""
        return Codec.decode(Health, self._http.get(ApiPaths.HEALTH))

    def models(self) -> ModelList:
        return Codec.decode(ModelList, self._http.get(ApiPaths.MODELS))

    def model(self, model_id: str) -> ModelObject:
        return Codec.decode(ModelObject, self._http.get(ApiPaths.model(model_id)))

    def status(self) -> dict:
        return self._http.get(ApiPaths.ADMIN_STATUS)

    @staticmethod
    def _multipart_head(boundary: str, fields: dict, filename: str) -> bytes:
        parts = []
        for key, value in fields.items():
            if value in (None, ""):
                continue
            parts.append(f'--{boundary}\r\nContent-Disposition: form-data; name="{key}"\r\n\r\n'
                         f"{value}")
        parts.append(f'--{boundary}\r\nContent-Disposition: form-data; name="file"; '
                     f'filename="{filename}"\r\nContent-Type: application/octet-stream\r\n\r\n')
        return ("\r\n".join(parts)).encode("utf-8")
