"""``AudioStream``: what every live audio socket of the client is (1.5, 1.7).

Open it with :meth:`AudioStream.open` (the socket, then the start frame), send audio as it is
captured (:meth:`send_audio`), and read :meth:`events` on a thread of its own; the iteration ends
when the server closes. An ``error`` event raises :class:`~omnia_infer.client.errors.InferError`
from :meth:`events`, as a refused request would. A subclass names the events it reads.

Holds ``AudioStream``.
"""

from __future__ import annotations

import contextlib
import json
from typing import Any, ClassVar, Generic, Iterator, Mapping, Optional, TypeVar

from omnia_infer.client.codec import Codec
from omnia_infer.client.errors import STATUS_OF, ErrorCode, ErrorDetail, InferError
from omnia_infer.client.streaming.websocket import CLOSE, TEXT, WebSocket

EventT = TypeVar("EventT")
StreamT = TypeVar("StreamT", bound="AudioStream")

#: The ``type`` of an event that ends any live audio socket.
_ERROR = "error"


class AudioStream(Generic[EventT]):
    """One open live audio socket (see the module docstring)."""

    #: The dataclass its server's text frames decode as (``type`` and ``error`` among its
    #: fields).
    event_type: ClassVar[Any] = None
    #: What it is, for a message about a frame that is no event.
    label: ClassVar[str] = "live audio"

    def __init__(self, socket: WebSocket) -> None:
        self._socket = socket

    @classmethod
    def open(cls: type[StreamT], url: str, headers: Mapping[str, str], start: Any,
             timeout: float = 30.0) -> StreamT:
        """Connect to ``url`` and send ``start`` (its start frame's dataclass).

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

    def cancel(self) -> None:
        """End it now: nothing more is judged or decoded; the socket closes."""
        with contextlib.suppress(OSError):
            self._socket.send_text(json.dumps({"type": "cancel"}))
        self._socket.close()

    def close(self) -> None:
        self._socket.close()

    def events(self) -> Iterator[EventT]:
        """Every event the server sends, until it closes (one reader at a time).

        Raises:
            InferError: an ``error`` event (the stream is closed then), or a message that is
                not an event.
        """
        while True:
            try:
                message = self._socket.receive()
            except OSError:
                if self._socket.closed:  # this side closed it while the read waited
                    return
                raise
            if message.opcode == CLOSE:
                return
            if message.opcode != TEXT:
                continue
            event = self.decode(message.text)
            if getattr(event, "type", "") == _ERROR:
                self._socket.close()
                raise self.error_of(event)
            yield event

    @classmethod
    def decode(cls, text: str) -> EventT:
        """One text frame as an event.

        Raises:
            InferError: it is not one.
        """
        try:
            data = json.loads(text)
        except ValueError:
            data = None
        if not isinstance(data, dict) or not data.get("type"):
            raise InferError(502, ErrorCode.ENGINE_ERROR,
                             f"the server sent a {cls.label} message that is not an event")
        return Codec.decode(cls.event_type, data)

    @staticmethod
    def error_of(event: Any, status: Optional[int] = None) -> InferError:
        """An ``error`` event as the :class:`InferError` a refused request raises."""
        detail = ErrorDetail.from_dict(event.error or {})
        return InferError(status or STATUS_OF.get(detail.code, 502), detail.code,
                          detail.message, **detail.extra)
