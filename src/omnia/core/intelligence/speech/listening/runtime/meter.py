"""What a listen hears now, a few times a second, for a live meter (pure).

A learner whose answer never starts cannot see why: too quiet for the start level, or loud
enough but not voice-like (Robust), or a microphone that sends nothing. :class:`LevelMeter`
turns the frames a listen reads into one :class:`MeterReading` every :data:`METER_MS` of
audio: the loudest frame since the last one, the room's floor, the level speech starts at, and
whether a voice is under way. The surface draws it (Voice Answer's listening chip, ADR-117).

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from omnia.core.intelligence.speech.listening.features import SILENCE_DB
from omnia.core.intelligence.speech.listening.turn import (
    ONSET,
    SPEAKING,
    TurnDetector,
)

#: How much audio one reading covers: five a second, enough to watch, cheap to draw.
METER_MS = 200


@dataclass(frozen=True)
class MeterReading:
    """What a listen heard over the last :data:`METER_MS`.

    Attributes:
        level_db: The loudest frame, in dBFS (:data:`SILENCE_DB`: digital silence only).
        floor_db: The room's noise floor now.
        start_db: The level speech has to reach to start now.
        voiced: A sound the voice activity calls voice is under way (a candidate start, or
            speech).
    """

    level_db: float
    floor_db: float
    start_db: float
    voiced: bool

    @property
    def silent(self) -> bool:
        """Whether it heard exact digital silence only."""
        return self.level_db <= SILENCE_DB


class LevelMeter:
    """Gathers a listen's frames into a reading every :data:`METER_MS`.

    Args:
        every_ms: How much audio one reading covers.
    """

    def __init__(self, every_ms: int = METER_MS) -> None:
        self._every = every_ms
        self._ms = 0
        self._peak = SILENCE_DB

    def feed(
        self, level_db: float, frame_ms: int, detector: TurnDetector
    ) -> Optional[MeterReading]:
        """Take one frame (after ``detector`` judged it); a reading once enough is heard."""
        self._peak = max(self._peak, level_db)
        self._ms += frame_ms
        if self._ms < self._every:
            return None
        reading = MeterReading(
            round(self._peak, 1),
            round(detector.floor_db, 1),
            round(detector.start_db(), 1),
            detector.state in (ONSET, SPEAKING),
        )
        self._ms, self._peak = 0, SILENCE_DB
        return reading
