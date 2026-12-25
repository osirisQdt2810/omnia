"""``InferClient``: one omnia-infer endpoint's ``/v1`` surface, over an injected
:class:`Transport`."""

from __future__ import annotations

from typing import Any, Iterator, Optional

from omnia_infer.client.api_paths import ApiPaths
from omnia_infer.client.codec import Codec
from omnia_infer.client.schemas.openai.chat import ChatCompletion, ChatCompletionRequest
from omnia_infer.client.schemas.openai.completions import Completion, CompletionRequest
from omnia_infer.client.schemas.openai.embeddings import EmbeddingList, EmbeddingRequest
from omnia_infer.client.schemas.openai.images import ImageList, ImageRequest, OcrPage
from omnia_infer.client.schemas.openai.models import ModelList, ModelObject
from omnia_infer.client.schemas.openai.speech import SpeechRequest, VoiceList
from omnia_infer.client.schemas.openai.transcription import (
    ActivityStart,
    SoundAlikes,
    StreamStart,
    Transcription,
    TranscriptScores,
    VerboseTranscription,
)
from omnia_infer.client.schemas.values import MODE_HEADER, Health
from omnia_infer.client.streaming import ActivityStream, TranscriptStream
from omnia_infer.client.transport import JsonExchange, Transport, UrllibTransport


class InferClient:
    """Talks one omnia-infer endpoint's ``/v1`` surface: chat, completions, embeddings, audio,
    images, text read off a page (OCR), and the model listing. Construction does no I/O.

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

    def score(self, model: str, audio: bytes, candidates: "list[str] | tuple[str, ...]",
              filename: str = "audio.wav", language: str = "") -> TranscriptScores:
        """``POST /v1/audio/score`` (1.3): how likely each of ``candidates`` is as the
        transcript of ``audio``, by a model with the ``score`` capability (a phoneme model
        scores their phonemes and says what it heard, 1.4)."""
        boundary = "omnia-infer-client-boundary"
        head = self._multipart_head(boundary, {"model": model, "language": language,
                                               "candidates": tuple(candidates)}, filename)
        tail = f"\r\n--{boundary}--\r\n".encode("utf-8")
        response = self._http.raw_post(ApiPaths.AUDIO_SCORE, head + audio + tail,
                                       f"multipart/form-data; boundary={boundary}")
        return Codec.decode(TranscriptScores, self._http.read_json(response))

    def stream_transcription(self, start: StreamStart,
                             timeout: float = 30.0) -> TranscriptStream:
        """``WebSocket /v1/audio/stream`` (1.5): a live transcription, opened and started.

        Its own socket, never the injected :class:`Transport` (a WebSocket is no request): the
        same base URL, token and mode header, ``timeout`` for the connection and handshake.

        Raises:
            ~omnia_infer.client.errors.InferError: the server refused it.
            OSError: the server could not be reached.
        """
        return TranscriptStream.open(self._http.base_url + ApiPaths.AUDIO_STREAM,
                                     self._socket_headers(), start, timeout)

    def stream_activity(self, start: ActivityStart, timeout: float = 30.0) -> ActivityStream:
        """``WebSocket /v1/audio/activity`` (1.7): where a live recording is speech, opened and
        started, on a socket of its own like :meth:`stream_transcription`.

        Raises:
            ~omnia_infer.client.errors.InferError: the server refused it.
            OSError: the server could not be reached.
        """
        return ActivityStream.open(self._http.base_url + ApiPaths.AUDIO_ACTIVITY,
                                   self._socket_headers(), start, timeout)

    def _socket_headers(self) -> dict[str, str]:
        """The token and the mode header, for a WebSocket's handshake."""
        return {k: v for k, v in self._http.headers().items() if k != "Content-Type"}

    def neighbours(self, word: str, limit: int = 3, language: str = "en") -> SoundAlikes:
        """``GET /v1/audio/neighbours`` (1.3): at most ``limit`` words that sound like
        ``word``."""
        from urllib.parse import urlencode

        query = urlencode({"word": word, "limit": limit, "language": language})
        return Codec.decode(SoundAlikes, self._http.get(f"{ApiPaths.AUDIO_NEIGHBOURS}?{query}"))

    def speak(self, request: SpeechRequest) -> bytes:
        import json

        body = json.dumps(Codec.encode(request)).encode("utf-8")
        return self._http.raw_post(ApiPaths.AUDIO_SPEECH, body, "application/json").body

    def voices(self, model: str = "") -> VoiceList:
        query = f"?model={model}" if model else ""
        return Codec.decode(VoiceList, self._http.get(ApiPaths.AUDIO_VOICES + query))

    def images(self, request: ImageRequest) -> ImageList:
        return Codec.decode(ImageList, self._http.post(ApiPaths.IMAGES_GENERATIONS, request))

    def ocr(self, model: str, file: bytes, filename: str = "page.png", *, language: str = "en",
            page: int = 0, dpi: int = 0) -> OcrPage:
        """``POST /v1/ocr`` (1.6): the text on ``file`` (a PNG or JPEG image, or a PDF, of
        which ``page``, from 0, is read at ``dpi``; 0: the server's 200), with its layout."""
        boundary = "omnia-infer-client-boundary"
        head = self._multipart_head(boundary, {"model": model, "language": language,
                                               "page": page, "dpi": dpi or None}, filename)
        tail = f"\r\n--{boundary}--\r\n".encode("utf-8")
        response = self._http.raw_post(ApiPaths.OCR, head + file + tail,
                                       f"multipart/form-data; boundary={boundary}")
        return Codec.decode(OcrPage, self._http.read_json(response))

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
            # A list or tuple is one part per item (a repeated field: ``candidates``).
            for item in value if isinstance(value, (list, tuple)) else (value,):
                if item in (None, ""):
                    continue
                parts.append(f'--{boundary}\r\nContent-Disposition: form-data; '
                             f'name="{key}"\r\n\r\n{item}')
        parts.append(f'--{boundary}\r\nContent-Disposition: form-data; name="file"; '
                     f'filename="{filename}"\r\nContent-Type: application/octet-stream\r\n\r\n')
        return ("\r\n".join(parts)).encode("utf-8")
