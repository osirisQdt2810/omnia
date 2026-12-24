"""One spoken turn, found in a stream of frames (pure).

The fifth stage of a listen, shared by every pipeline: :class:`TurnDetector` is the state
machine (calibrating → listening → onset → speaking → done) that turns frames into at most
three :class:`TurnEvent` s, judging each frame with the listen's voice activity
(:mod:`..activity`) over its noise floor (:mod:`..noise`).

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

from omnia.core.intelligence.speech.listening.turn.detector import (
    CALIBRATING,
    DONE,
    LISTENING,
    ONSET,
    SPEAKING,
    TurnDetector,
)
from omnia.core.intelligence.speech.listening.turn.events import (
    LOUD_AT_TIMEOUT,
    MAX_DURATION,
    NO_SPEECH,
    PAUSED,
    READY,
    SILENCE,
    SPEECH_STARTED,
    TURN_ENDED,
    TurnEvent,
)

__all__ = [
    "CALIBRATING",
    "DONE",
    "LISTENING",
    "LOUD_AT_TIMEOUT",
    "MAX_DURATION",
    "NO_SPEECH",
    "ONSET",
    "PAUSED",
    "READY",
    "SILENCE",
    "SPEAKING",
    "SPEECH_STARTED",
    "TURN_ENDED",
    "TurnDetector",
    "TurnEvent",
]
