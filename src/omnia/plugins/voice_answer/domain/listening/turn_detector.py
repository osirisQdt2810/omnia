"""One spoken turn, found in a stream of frame levels: when it starts and when it ends (pure).

:class:`TurnDetector` is an energy-based voice activity detector with endpointing, the way a
voice-chat app listens for one turn. It is fed one level per frame (:mod:`.frame_levels`) and
answers with at most three events:

1. :data:`SPEECH_STARTED` once a sound has risen above the start level and lasted long enough
   to be speech (a blip shorter than the minimum speech length is not);
2. then :data:`TURN_ENDED` after a continuous silence of the end-of-speech length (a shorter
   pause is hesitation, and the answer goes on), or at the hard maximum;
3. or, instead of both, :data:`NO_SPEECH` when nothing was said within the start timeout.

Its states::

    calibrating ──> listening ──> onset ──> speaking ──> done (turn ended)
                       ^   │        │
                       └───┼────────┘ (a blip: back to listening)
                           └──> done (no speech, at the start timeout)

The noise floor is measured while calibrating (the lower quartile of those frames, so speech
that begins inside them does not lift it), then follows the room while listening: it falls
quickly to a quieter frame and rises slowly towards a louder one that is still not speech.
It is frozen once speech starts, so a long answer cannot teach it that speech is the room.

Time is the audio's own (frames counted), never the clock: the same frames always give the
same answer, which is what makes this testable on synthetic audio.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from omnia.plugins.voice_answer.domain.listening.endpointing import (
    HYSTERESIS_DB,
    ONSET_GAP_MS,
    Endpointing,
)
from omnia.plugins.voice_answer.domain.listening.frame_levels import FRAME_MS

SPEECH_STARTED = "speech_started"
TURN_ENDED = "turn_ended"
NO_SPEECH = "no_speech"
#: Why a turn ended.
SILENCE = "silence"
MAX_DURATION = "max_duration"

CALIBRATING = "calibrating"
LISTENING = "listening"
ONSET = "onset"
SPEAKING = "speaking"
DONE = "done"

#: The noise floor is kept inside this range (dBFS): below it a digital-silence input would
#: make every breath speech; above it, speech heard while calibrating would make the room
#: sound louder than any voice.
FLOOR_MIN_DB = -75.0
FLOOR_MAX_DB = -38.0
#: How fast the floor follows the room, per frame, towards a quieter and a louder frame.
_FALL = 0.3
_RISE = 0.02


@dataclass(frozen=True)
class TurnEvent:
    """What the detector found, and when (milliseconds of audio since listening began).

    Attributes:
        kind: :data:`SPEECH_STARTED`, :data:`TURN_ENDED` or :data:`NO_SPEECH`.
        at_ms: When it happened. A start is placed where its sound began, not where it was
            confirmed; an end where the turn was ended (after the silence).
        reason: For :data:`TURN_ENDED`, :data:`SILENCE` or :data:`MAX_DURATION`.
    """

    kind: str
    at_ms: int
    reason: str = ""


class TurnDetector:
    """Endpoints one turn from frame levels (see the module docstring).

    Args:
        endpointing: The timings and sensitivity.
        frame_ms: The frame each level covers.
    """

    def __init__(self, endpointing: Endpointing, frame_ms: int = FRAME_MS) -> None:
        self._config = endpointing
        self._frame_ms = frame_ms
        self._state = CALIBRATING
        self._elapsed = 0
        self._calibration: list[float] = []
        self.floor_db = FLOOR_MIN_DB
        # The sound that may be the start of speech: where it began, how much of it was loud
        # enough, and how long it has been quiet since.
        self._onset_at = 0
        self._voiced = 0
        self._gap = 0
        # Speaking: when speech began and how long the current silence is.
        self.speech_at: Optional[int] = None
        self._silence = 0

    @property
    def state(self) -> str:
        """Where the detector is (``calibrating`` … ``done``)."""
        return self._state

    @property
    def done(self) -> bool:
        """Whether the turn is over (ended, or nothing was said)."""
        return self._state == DONE

    @property
    def heard_ms(self) -> int:
        """Milliseconds of audio fed so far."""
        return self._elapsed

    def start_db(self) -> float:
        """The level speech has to reach to start, over the floor measured so far."""
        return self._config.levels.start_db(self.floor_db)

    def feed(self, level_db: float) -> Optional[TurnEvent]:
        """Take the next frame's level; return the event it caused, if any."""
        if self._state == DONE:
            return None
        frame_at = self._elapsed
        self._elapsed += self._frame_ms
        if self._state == CALIBRATING:
            return self._calibrate(level_db)
        if self._state == SPEAKING:
            return self._speak(level_db)
        if self._state == ONSET:
            event = self._onset(level_db)
            if event is not None or self._state == ONSET:
                return event
        elif level_db >= self.start_db():
            self._state, self._onset_at, self._voiced, self._gap = (
                ONSET,
                frame_at,
                self._frame_ms,
                0,
            )
            return self._confirm()
        else:
            self._follow_room(level_db)
        return self._timed_out()

    # --- the states -----------------------------------------------------------------------
    def _calibrate(self, level_db: float) -> Optional[TurnEvent]:
        self._calibration.append(level_db)
        if self._elapsed >= self._config.calibration_ms:
            quiet = sorted(self._calibration)[len(self._calibration) // 4]
            self.floor_db = _clamp(quiet)
            self._state = LISTENING
        return self._timed_out()

    def _onset(self, level_db: float) -> Optional[TurnEvent]:
        """A candidate start: confirmed by enough speech, dropped by a long enough gap."""
        if level_db >= self.start_db() - HYSTERESIS_DB:
            self._voiced += self._frame_ms
            self._gap = 0
            return self._confirm()
        self._gap += self._frame_ms
        if self._gap > ONSET_GAP_MS:
            self._state = LISTENING
        return None

    def _confirm(self) -> Optional[TurnEvent]:
        if self._voiced < self._config.min_speech_ms:
            return None
        self._state, self.speech_at, self._silence = SPEAKING, self._onset_at, 0
        return TurnEvent(SPEECH_STARTED, self._onset_at)

    def _speak(self, level_db: float) -> Optional[TurnEvent]:
        if level_db >= self.start_db() - HYSTERESIS_DB:
            self._silence = 0
        else:
            self._silence += self._frame_ms
        if self._silence >= self._config.end_silence_ms:
            return self._end(SILENCE)
        if self._elapsed - (self.speech_at or 0) >= self._config.max_speech_ms:
            return self._end(MAX_DURATION)
        return None

    def _end(self, reason: str) -> TurnEvent:
        self._state = DONE
        return TurnEvent(TURN_ENDED, self._elapsed, reason)

    def _timed_out(self) -> Optional[TurnEvent]:
        if self._state in (CALIBRATING, LISTENING) and (
            self._elapsed >= self._config.start_timeout_ms
        ):
            self._state = DONE
            return TurnEvent(NO_SPEECH, self._elapsed)
        return None

    def _follow_room(self, level_db: float) -> None:
        """Let the floor follow a frame that is not speech (listening only)."""
        rate = _FALL if level_db < self.floor_db else _RISE
        self.floor_db = _clamp(self.floor_db + rate * (level_db - self.floor_db))


def _clamp(floor_db: float) -> float:
    return min(FLOOR_MAX_DB, max(FLOOR_MIN_DB, floor_db))
