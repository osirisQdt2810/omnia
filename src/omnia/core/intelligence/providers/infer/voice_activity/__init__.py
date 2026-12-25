"""Speech or noise over omnia-infer's ``WebSocket /v1/audio/activity`` (ADR-149).

- :mod:`.detector`: :class:`InferSpeechDetector`, an endpoint's voice-activity model.
- :mod:`.track`: :class:`LiveTrack`, one listen's socket on threads of its own.
- :mod:`.activity_socket`: :class:`ActivitySocket`, the route's frames.

Pure, apart from the socket: no ``aqt``/``anki``.
"""

from __future__ import annotations

from omnia.core.intelligence.providers.infer.voice_activity.activity_socket import (
    ActivitySocket,
)
from omnia.core.intelligence.providers.infer.voice_activity.detector import (
    InferSpeechDetector,
)
from omnia.core.intelligence.providers.infer.voice_activity.track import LiveTrack

__all__ = ["ActivitySocket", "InferSpeechDetector", "LiveTrack"]
