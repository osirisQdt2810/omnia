"""The client side of omnia-infer's live audio sockets, stdlib only.

    websocket.py          WebSocket, SocketMessage: RFC 6455's client side over one connection
    live_audio.py         AudioStream: what both streams share (start, audio, events, cancel);
                          a base, opened through one of the two below
    transcript_stream.py  TranscriptStream: one live transcription (1.5, D50)
    activity.py           ActivityStream: where a live recording is speech (1.7, D52)
"""

from omnia_infer.client.streaming.activity import ActivityStream
from omnia_infer.client.streaming.live_audio import AudioStream
from omnia_infer.client.streaming.transcript_stream import TranscriptStream
from omnia_infer.client.streaming.websocket import SocketMessage, WebSocket

__all__ = ["ActivityStream", "AudioStream", "SocketMessage", "TranscriptStream", "WebSocket"]
