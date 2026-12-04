"""Hands-free listening: a pure, energy-based voice activity detector with endpointing.

Nothing here touches a microphone or a thread; it reads bytes and levels, so every rule is
tested on synthetic audio:

* :mod:`.frame_levels` — :class:`FrameLevels`, raw PCM chunks as one dBFS level per 20 ms frame.
* :mod:`.turn_detector` — :class:`TurnDetector`, those levels as one turn: speech started, turn
  ended (after a long enough silence, or at the maximum), or nothing said in time.
* :mod:`.endpointing` — :class:`Endpointing`, the timings and the sensitivity a listen uses, and
  why those are the defaults.
"""

from __future__ import annotations

from omnia.plugins.voice_answer.domain.listening.endpointing import (
    SENSITIVITIES,
    Endpointing,
    Sensitivity,
    sensitivity,
)
from omnia.plugins.voice_answer.domain.listening.frame_levels import (
    FRAME_MS,
    SILENCE_DB,
    FrameLevels,
)
from omnia.plugins.voice_answer.domain.listening.turn_detector import (
    MAX_DURATION,
    NO_SPEECH,
    SILENCE,
    SPEECH_STARTED,
    TURN_ENDED,
    TurnDetector,
    TurnEvent,
)

__all__ = [
    "FRAME_MS",
    "MAX_DURATION",
    "NO_SPEECH",
    "SENSITIVITIES",
    "SILENCE",
    "SILENCE_DB",
    "SPEECH_STARTED",
    "TURN_ENDED",
    "Endpointing",
    "FrameLevels",
    "Sensitivity",
    "TurnDetector",
    "TurnEvent",
    "sensitivity",
]
