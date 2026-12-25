"""``TranscriptStream``: one live transcription over ``WebSocket /v1/audio/stream`` (1.5, D50).

An :class:`~omnia_infer.client.streaming.live_audio.AudioStream` opened with a
:class:`StreamStart`: its events are ``ready``, then ``partial`` as the speaker talks, an
``endpoint`` when they stop, and after :meth:`TranscriptStream.finish` the ``final``.

Holds ``TranscriptStream``.
"""

from __future__ import annotations

import json
from typing import ClassVar

from omnia_infer.client.schemas.openai.transcription import StreamEvent
from omnia_infer.client.streaming.live_audio import AudioStream


class TranscriptStream(AudioStream[StreamEvent]):
    """One open live transcription (see the module docstring)."""

    event_type: ClassVar[type] = StreamEvent
    label: ClassVar[str] = "live-transcription"

    def finish(self) -> None:
        """No more audio: the server decodes the whole utterance and sends ``final``."""
        self._socket.send_text(json.dumps({"type": "finish"}))
