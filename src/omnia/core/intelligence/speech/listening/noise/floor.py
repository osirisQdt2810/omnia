"""The room's noise floor, measured and followed through one listen (pure).

Speech is what rises a margin above the room, so every listen first measures the room: the
first frames (the calibration) give the floor as their lower quartile, so speech that begins
inside them does not lift it; when they rise and fall as only speech does, speech fills them,
and the quietest one is the nearest there is to the room. After that the floor follows the
room on the frames that are not speech: it falls quickly to a quieter frame and rises slowly
towards a louder one.

Two ways to follow it, and the first is the default (the floor every listen has always had):

* **Standard**: frozen once a sound may be speech, so a long answer cannot teach it that speech
  is the room. A noise that starts during the answer is then never learnt.
* **Robust** (``learns_during_speech``): it keeps learning from every frame the voice activity
  says is not voice, during the answer too, so a fan or a hiss that starts mid-answer becomes
  the room within a few seconds instead of keeping the answer open.

A frame of exact digital silence is never the room: a headset's noise gate sends them between
syllables, and the floor learnt from them would sink to its minimum (ADR-117).
"""

from __future__ import annotations

from omnia.core.intelligence.speech.listening.features import SILENCE_DB

#: The noise floor is kept inside this range (dBFS): below it a digital-silence input would
#: make every breath speech; above it, speech heard while calibrating would make the room
#: sound louder than any voice.
FLOOR_MIN_DB = -75.0
FLOOR_MAX_DB = -38.0
#: A room holds one level: a calibration that varies by this much (dB) was talked over.
TALKED_OVER_DB = 12.0
#: How fast the floor follows the room, per frame, towards a quieter and a louder frame.
_FALL = 0.3
_RISE = 0.02


class NoiseFloorTracker:
    """The noise floor of one listen, in dBFS.

    Args:
        learns_during_speech: Robust: keep following the room on frames that are not voice
            while speech is under way (Standard freezes it then).
    """

    def __init__(self, *, learns_during_speech: bool = False) -> None:
        self.learns_during_speech = learns_during_speech
        self.floor_db = FLOOR_MIN_DB
        self._calibration: list[float] = []

    def calibrate(self, level_db: float) -> None:
        """Take one frame of the calibration (not one of digital silence)."""
        if level_db > SILENCE_DB:
            self._calibration.append(level_db)

    def settle(self) -> None:
        """End the calibration: the floor is its lower quartile, or its quietest frame when it
        was talked over."""
        if self._calibration:
            ordered = sorted(self._calibration)
            talked_over = ordered[-1] - ordered[0] >= TALKED_OVER_DB
            self.floor_db = _clamp(ordered[0 if talked_over else len(ordered) // 4])

    def follow(self, level_db: float) -> None:
        """Let the floor follow a frame that is not speech (not one of digital silence)."""
        if level_db <= SILENCE_DB:
            return
        rate = _FALL if level_db < self.floor_db else _RISE
        self.floor_db = _clamp(self.floor_db + rate * (level_db - self.floor_db))


def _clamp(floor_db: float) -> float:
    return min(FLOOR_MAX_DB, max(FLOOR_MIN_DB, floor_db))
