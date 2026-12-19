"""``TranscriptStream``: one live transcription over ``WebSocket /v1/audio/stream`` (1.5, D50).

Open it with :meth:`TranscriptStream.open` (the socket, then the :class:`StreamStart`), send
audio as it is captured (:meth:`send_audio`: 16-bit little-endian mono PCM at the start's
rate), and read :meth:`events` on a thread of its own: ``ready``, then ``partial`` events as
the speaker talks, an ``endpoint`` when they stop, and after :meth:`finish` the ``final``;
the iteration ends when the server closes. An ``error`` event raises
:class:`~omnia_infer.client.errors.InferError` from :meth:`events`, as a refused request would.

Holds ``TranscriptStream``.
"""

from __future__ import annotations

import contextlib
import json
from typing import Iterator, Mapping, Optional

from omnia_infer.client.codec import Codec
from omnia_infer.client.errors import STATUS_OF, ErrorCode, ErrorDetail, InferError
from omnia_infer.client.schemas.openai.transcription import (
    StreamEvent,
    StreamEventType,
    StreamStart,
)
from omnia_infer.client.streaming.websocket import CLOSE, TEXT, WebSocket


class TranscriptStream:
    """One open live transcription (see the module docstring)."""

    def __init__(self, socket: WebSocket) -> None:
        self._socket = socket

    @classmethod
    def open(cls, url: str, headers: Mapping[str, str], start: StreamStart,
             timeout: float = 30.0) -> TranscriptStream:
        """Connect to ``url`` (the server's ``/v1/audio/stream``) and send ``start``.

        Raises:
            InferError: the server refused the socket (a bad token, an old server).
            OSError: it could not be reached.
        """
        socket = WebSocket.connect(url, headers, timeout)
        stream = cls(socket)
        try:
            socket.send_text(json.dumps(Codec.encode(start)))
        except OSError:
            socket.close()
            raise
        return stream

    @property
    def closed(self) -> bool:
        return self._socket.closed

    def send_audio(self, pcm: bytes) -> None:
        """One chunk of audio (16-bit little-endian mono, the start's rate); empty is skipped.

        Raises:
            OSError: the stream is closed.
        """
        if pcm:
            self._socket.send_binary(pcm)

    def finish(self) -> None:
        """No more audio: the server decodes the whole utterance and sends ``final``."""
        self._socket.send_text(json.dumps({"type": "finish"}))

    def cancel(self) -> None:
        """Drop the transcription: no ``final`` is decoded; the socket closes."""
        with contextlib.suppress(OSError):
            self._socket.send_text(json.dumps({"type": "cancel"}))
        self._socket.close()

    def close(self) -> None:
        self._socket.close()

    def events(self) -> Iterator[StreamEvent]:
        """Every event the server sends, until it closes (one reader at a time).

        Raises:
            InferError: an ``error`` event (the stream is closed then), or a message that is
                not an event.
        """
        while True:
            message = self._socket.receive()
            if message.opcode == CLOSE:
                return
            if message.opcode != TEXT:
                continue
            event = self.decode(message.text)
            if event.type == StreamEventType.ERROR:
                self._socket.close()
                raise self.error_of(event)
            yield event

    @staticmethod
    def decode(text: str) -> StreamEvent:
        """One text frame as a :class:`StreamEvent`.

        Raises:
            InferError: it is not one.
        """
        try:
            data = json.loads(text)
        except ValueError:
            data = None
        if not isinstance(data, dict) or not data.get("type"):
            raise InferError(502, ErrorCode.ENGINE_ERROR,
                             "the server sent a live-transcription message that is not an event")
        return Codec.decode(StreamEvent, data)

    @staticmethod
    def error_of(event: StreamEvent, status: Optional[int] = None) -> InferError:
        """An ``error`` event as the :class:`InferError` a refused request raises."""
        detail = ErrorDetail.from_dict(event.error or {})
        return InferError(status or STATUS_OF.get(detail.code, 502), detail.code,
                          detail.message, **detail.extra)
