"""A live transcription's client side (1.5, D50): ``WebSocket /v1/audio/stream``, stdlib only.

    websocket.py          WebSocket, SocketMessage: RFC 6455's client side over one connection
    transcript_stream.py  TranscriptStream: one live transcription (start, audio, finish,
                          events)
"""

from omnia_infer.client.streaming.transcript_stream import TranscriptStream
from omnia_infer.client.streaming.websocket import SocketMessage, WebSocket

__all__ = ["SocketMessage", "TranscriptStream", "WebSocket"]
