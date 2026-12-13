"""When a spoken turn starts and ends: the endpointing parameters (pure).

The numbers follow how voice-chat apps detect a turn, adjusted for an answer to a flashcard
(Voice Answer's hands-free mode, where they were tuned) and kept for a question to the
Assistant:

* **A noise floor, then a margin above it.** The first :data:`CALIBRATION_MS` of every listen
  are the room as it is (the card's own audio has finished by then); speech is what rises a
  :class:`Sensitivity`'s margin above that floor, and never less than its absolute minimum, so a
  dead-silent room does not turn a breath into speech.
* **Hysteresis.** Speech has to reach the start level to begin, and only has to stay above a
  level :data:`HYSTERESIS_DB` lower to continue, so a word that trails off is not cut.
* **A minimum speech length** (:data:`MIN_SPEECH_MS`, 0.3 s): a click, a cough or a chair is
  shorter, and is not taken for the start of an answer.
* **A silence duration** (the learner's *end-of-speech silence*, default 1.2 s): only a pause
  that long ends the turn. OpenAI's Realtime API ends a turn after 500 ms of silence, tuned for
  chat, where replies are quick; someone recalling an answer pauses to think, and a pause
  shorter than this is a pause, not the end.
* **A start timeout** (default 6 s): nothing said by then is an empty answer.
* **A hard maximum** (default 60 s) from the start of speech, for the answer that never pauses.

Prefix padding (keeping the audio just before speech was detected) needs no number here: the
recording runs from the first moment of listening, so nothing before the detected start is lost.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

#: How long each listen measures the room before it listens for speech.
CALIBRATION_MS = 300
#: Speech shorter than this, in total, is a blip (a click, a cough), not the start of an answer.
MIN_SPEECH_MS = 300
#: A start is abandoned when the sound stops for longer than this before reaching
#: :data:`MIN_SPEECH_MS`: two clicks a second apart are not one word.
ONSET_GAP_MS = 150
#: How far below the start level speech may fall and still count as speech.
HYSTERESIS_DB = 3.0
#: A stream whose first this-many milliseconds are exact digital silence (all-zero samples) is
#: dead, not a quiet room: a real microphone always carries some noise (ADR-099).
DEAD_INPUT_MS = 1000
#: By the clock: a listen that has measured no audio at all by now has a stream that delivers
#: nothing (ADR-099).
NO_AUDIO_MS = 1500

LOW = "low"
MEDIUM = "medium"
HIGH = "high"
#: The stored sensitivities, least to most sensitive.
SENSITIVITIES = (LOW, MEDIUM, HIGH)


@dataclass(frozen=True)
class Sensitivity:
    """How loud speech must be: a margin above the noise floor, and an absolute minimum.

    Attributes:
        margin_db: Decibels above the measured noise floor that speech starts at.
        min_start_db: The lowest start level, in dBFS, however quiet the room.
    """

    margin_db: float
    min_start_db: float

    def start_db(self, floor_db: float) -> float:
        """The level speech starts at over a room whose floor is ``floor_db``."""
        return max(floor_db + self.margin_db, self.min_start_db)


#: By stored value. Low suits a noisy room (only a clear voice starts a turn); high a quiet
#: voice in a quiet room.
_SENSITIVITY = {
    LOW: Sensitivity(margin_db=13.0, min_start_db=-45.0),
    MEDIUM: Sensitivity(margin_db=9.0, min_start_db=-52.0),
    HIGH: Sensitivity(margin_db=6.0, min_start_db=-60.0),
}


def sensitivity(value: str) -> Sensitivity:
    """The levels a stored sensitivity stands for; an unknown one reads as medium (ADR-024)."""
    return _SENSITIVITY.get(str(value), _SENSITIVITY[MEDIUM])


@dataclass(frozen=True)
class Endpointing:
    """One hands-free listen's timings, in milliseconds of audio, and its sensitivity.

    Attributes:
        start_timeout_ms: Nothing said by then: the answer is empty.
        end_silence_ms: A pause this long after speech ends the turn.
        max_speech_ms: The longest an answer runs, from the start of speech.
        sensitivity: The stored sensitivity (:data:`SENSITIVITIES`).
        min_speech_ms: Total speech below this is a blip.
        calibration_ms: How long the room is measured first.
    """

    start_timeout_ms: int = 6000
    end_silence_ms: int = 1200
    max_speech_ms: int = 60_000
    sensitivity: str = MEDIUM
    min_speech_ms: int = MIN_SPEECH_MS
    calibration_ms: int = CALIBRATION_MS

    @classmethod
    def from_settings(cls, settings: Any) -> Endpointing:
        """The timings a settings object asks for (seconds there, milliseconds here).

        ``settings`` has ``start_timeout_seconds``, ``end_silence_seconds``,
        ``max_duration_seconds`` and ``sensitivity`` (Voice Answer's ``VoiceAnswerSettings``);
        typed loosely so this seam imports no feature's settings model.
        """
        return cls(
            start_timeout_ms=_ms(settings.start_timeout_seconds),
            end_silence_ms=_ms(settings.end_silence_seconds),
            max_speech_ms=_ms(settings.max_duration_seconds),
            sensitivity=str(settings.sensitivity),
        )

    @property
    def levels(self) -> Sensitivity:
        """The levels :attr:`sensitivity` stands for."""
        return sensitivity(self.sensitivity)


def _ms(seconds: float) -> int:
    return max(0, round(float(seconds) * 1000))
