"""``ActivityStream``: where a live recording is speech, over ``WebSocket /v1/audio/activity``
(1.7, D52).

An :class:`~omnia_infer.client.streaming.live_audio.AudioStream` opened with an
:class:`~omnia_infer.client.schemas.openai.transcription.ActivityStart`: its events are one
``ready`` (with ``window_ms``), then an ``activity`` per stretch of audio judged, each window's
speech probability in order. There is no ``finish``: a client stops by closing or cancelling.

Holds ``ActivityStream``.
"""

from __future__ import annotations

from typing import ClassVar

from omnia_infer.client.schemas.openai.transcription import ActivityEvent
from omnia_infer.client.streaming.live_audio import AudioStream


class ActivityStream(AudioStream[ActivityEvent]):
    """One open voice-activity stream (see the module docstring)."""

    event_type: ClassVar[type] = ActivityEvent
    label: ClassVar[str] = "voice-activity"
