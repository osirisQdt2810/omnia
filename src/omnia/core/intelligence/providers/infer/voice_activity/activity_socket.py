"""``ActivitySocket``: the frames of omnia-infer 1.7's ``WebSocket /v1/audio/activity``.

A ``start`` text frame (the model and the audio's rate), then binary frames of 16-bit mono PCM;
back come one ``ready`` (``window_ms``), then ``activity`` frames, each the next windows' speech
probabilities (``first``, ``probabilities``), or one ``error``.

It speaks through the vendored client's own ``WebSocket``, which 1.6 already has, so it needs no
newer copy of the client than the runtime Omnia installs.
"""

from __future__ import annotations

import json
from collections.abc import Iterator, Mapping
from typing import Any

#: The route (1.7).
PATH = "/v1/audio/activity"
READY = "ready"
ACTIVITY = "activity"
_ERROR = "error"


class ActivitySocket:
    """One open voice-activity stream.

    Args:
        socket: The vendored client's ``WebSocket``, open.
    """

    def __init__(self, socket: Any) -> None:
        self._socket = socket

    @classmethod
    def open(
        cls,
        base_url: str,
        headers: Mapping[str, str],
        *,
        model: str,
        sample_rate: int,
        timeout: float,
    ) -> ActivitySocket:
        """Connect to the server at ``base_url`` and send the start (``model`` ``""``: the
        server's first installed voice-activity model).

        Raises:
            InferError: The server refused the socket (a wrong key, a server without it).
            OSError: It could not be reached.
        """
        from omnia.core.intelligence.providers.infer.client import WebSocket

        socket = WebSocket.connect(base_url + PATH, headers, timeout)
        start = {"type": "start", "model": model, "sample_rate": sample_rate}
        try:
            socket.send_text(json.dumps(start))
        except OSError:
            socket.close()
            raise
        return cls(socket)

    def send_audio(self, pcm16: bytes) -> None:
        """Send one chunk.

        Raises:
            OSError: The socket is closed.
        """
        self._socket.send_binary(pcm16)

    def close(self) -> None:
        """Close it; a read waiting on it ends."""
        self._socket.close()

    def events(self) -> Iterator[Mapping[str, Any]]:
        """Every frame the server sends, as its JSON, until the socket closes.

        Raises:
            InferError: The server's ``error`` frame.
            OSError: The connection failed.
        """
        from omnia.core.intelligence.providers.infer.client import (
            StreamEvent,
            TranscriptStream,
        )

        while True:
            message = self._socket.receive()
            if self._socket.closed:
                return
            try:
                event = json.loads(message.text)
            except ValueError:
                continue
            if not isinstance(event, dict):
                continue
            if event.get("type") == _ERROR:
                # The error frame is every live socket's of the server's: the same decoder.
                raise TranscriptStream.error_of(
                    StreamEvent(_ERROR, error=event.get("error"))
                )
            yield event
