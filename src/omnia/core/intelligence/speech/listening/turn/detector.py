"""One spoken turn, found in a stream of frames: when it starts and when it ends (pure).

:class:`TurnDetector` is a voice activity detector with endpointing, the way a voice-chat app
listens for one turn. It is fed one frame at a time (its level, and whatever else the listen's
:class:`~..activity.VoiceActivity` reads) and answers with at most three events
(:mod:`.events`):

1. :data:`SPEECH_STARTED` once a sound the activity calls voice has lasted long enough to be
   speech (a blip shorter than the minimum speech length is not);
2. then :data:`TURN_ENDED` after a continuous silence of the end-of-speech length (a shorter
   pause is hesitation, and the answer goes on), or at the hard maximum;
3. or, instead of both, :data:`NO_SPEECH` when nothing was said within the start timeout.

While speaking, a listen whose ``pause_ms`` is set also hears of each pause that long
(:data:`PAUSED`, once a pause, and only when it is shorter than the end-of-speech silence): the
turn goes on.

Its states::

    calibrating ──> listening ──> onset ──> speaking ──> done (turn ended)
                       ^   │        │
                       └───┼────────┘ (a blip: back to listening)
                           └──> done (no speech, at the start timeout)

What counts as voice is the activity's (Standard's energy gate unless the listen's
:class:`~..endpointing.NoiseHandling` names another); the room's level is the
:class:`~..noise.NoiseFloorTracker`'s: measured while calibrating, then followed on every frame
that is not voice while listening, and, only when the activity asks for it (Robust), during
speech too; the activity is shown the same frames (:meth:`~..activity.VoiceActivity.room`).

Speech may begin before the room is measured (the learner answers as the microphone opens):
when any calibration frame reaches the start level, those frames are gone through again once
the floor is known, so a word said there starts the turn where it began.

Two things a headset does are not taken for silence (ADR-117): exact digital silence between
syllables (its noise gate) neither confirms nor drops a candidate start, up to
:data:`~..endpointing.ZERO_GAP_MS` in a row; and a listen that reaches its start timeout
without a confirmed start but heard sound well above the start level
(:data:`~..endpointing.LOUD_TIMEOUT_DB`, for at least the activity's own
:attr:`~..activity.VoiceActivity.min_speech_ms`) ends as a turn (:data:`LOUD_AT_TIMEOUT`), so
what was said is transcribed instead of lost.

Time is the audio's own (frames counted), never the clock: the same frames always give the
same answer, which is what makes this testable on synthetic audio.
"""

from __future__ import annotations

from typing import Optional

from omnia.core.intelligence.speech.listening.activity import (
    ACTIVITIES,
    VoiceActivity,
)
from omnia.core.intelligence.speech.listening.endpointing import (
    LOUD_TIMEOUT_DB,
    ONSET_GAP_MS,
    ZERO_GAP_MS,
    Endpointing,
)
from omnia.core.intelligence.speech.listening.features import (
    FRAME_MS,
    SILENCE_DB,
    FrameFeatures,
)
from omnia.core.intelligence.speech.listening.noise import NoiseFloorTracker
from omnia.core.intelligence.speech.listening.turn.events import (
    LOUD_AT_TIMEOUT,
    MAX_DURATION,
    NO_SPEECH,
    PAUSED,
    SILENCE,
    SPEECH_STARTED,
    TURN_ENDED,
    TurnEvent,
)

CALIBRATING = "calibrating"
LISTENING = "listening"
ONSET = "onset"
SPEAKING = "speaking"
DONE = "done"


class TurnDetector:
    """Endpoints one turn from frames (see the module docstring).

    Args:
        endpointing: The timings, the sensitivity and the noise handling.
        frame_ms: The frame each level covers.
        activity: What counts as voice; the one ``endpointing`` asks for by default.
        floor: The room's level; the floor that activity pairs with by default.
    """

    def __init__(
        self,
        endpointing: Endpointing,
        frame_ms: int = FRAME_MS,
        *,
        activity: Optional[VoiceActivity] = None,
        floor: Optional[NoiseFloorTracker] = None,
    ) -> None:
        self._config = endpointing
        self._frame_ms = frame_ms
        self.activity = activity or ACTIVITIES.create(endpointing)
        self._floor = floor or NoiseFloorTracker(
            learns_during_speech=self.activity.learns_floor_during_speech
        )
        self._state = CALIBRATING
        self._elapsed = 0
        # The calibration's frames, gone through again when speech is among them.
        self._first: list[FrameFeatures] = []
        # The sound that may be the start of speech: where it began, how much of it was loud
        # enough, and how long it has been quiet since.
        self._onset_at = 0
        self._voiced = 0
        self._gap = 0
        self._zeros = 0
        # Listening: how long the sound has been at the start level without a break.
        self._rising = 0
        # Before speech: how long the sound was at the start level or above, and its peak.
        self._loud = 0
        self.peak_db = SILENCE_DB
        # Speaking: when speech began and how long the current silence is.
        self.speech_at: Optional[int] = None
        self._silence = 0
        # The silence now under way was reported as a pause.
        self._paused = False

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

    @property
    def floor_db(self) -> float:
        """The room's noise floor now, in dBFS."""
        return self._floor.floor_db

    def start_db(self) -> float:
        """The level speech has to reach to start, over the floor measured so far."""
        return self.activity.start_db(self.floor_db)

    def feed(self, level_db: float) -> Optional[TurnEvent]:
        """Take the next frame's level alone; return the event it caused, if any."""
        return self.feed_frame(FrameFeatures(level_db))

    def feed_frame(self, frame: FrameFeatures) -> Optional[TurnEvent]:
        """Take the next frame; return the event it caused, if any."""
        if self._state == DONE:
            return None
        frame_at = self._elapsed
        self._elapsed += self._frame_ms
        if self._state == CALIBRATING:
            return self._calibrate(frame)
        return self._hear(frame, frame_at)

    # --- the states -----------------------------------------------------------------------
    def _calibrate(self, frame: FrameFeatures) -> Optional[TurnEvent]:
        self._floor.calibrate(frame.level_db)
        self._first.append(frame)
        if self._elapsed < self._config.calibration_ms:
            return self._timed_out()
        self._floor.settle()
        self._state = LISTENING
        first, self._first = self._first, []
        started: Optional[TurnEvent] = None
        if any(f.level_db >= self.start_db() for f in first):
            for index, early in enumerate(first):
                started = self._hear(early, index * self._frame_ms) or started
        else:
            for early in first:
                self.activity.room(early)
        return started or self._timed_out()

    def _hear(self, frame: FrameFeatures, frame_at: int) -> Optional[TurnEvent]:
        """Take one frame that began at ``frame_at``, the room being known."""
        if self._state == SPEAKING:
            return self._speak(frame)
        self._measure(frame)
        if self._state == ONSET:
            event = self._onset(frame)
            if event is not None or self._state == ONSET:
                return event
        elif self.activity.voiced(frame, self.floor_db, holding=False):
            # The activity may only be sure a few frames in: the loud frames before belong to
            # the same sound, or a word of 100 ms counts for half of itself and is dropped.
            before = min(self._rising, self.activity.lag_ms)
            self._state, self._onset_at, self._voiced, self._gap, self._zeros = (
                ONSET,
                frame_at - before,
                self._frame_ms + before,
                0,
                0,
            )
            self._rising = 0
            return self._confirm()
        else:
            loud = frame.level_db >= self.start_db()
            self._rising = self._rising + self._frame_ms if loud else 0
            self._room(frame)
        return self._timed_out()

    def _onset(self, frame: FrameFeatures) -> Optional[TurnEvent]:
        """A candidate start: confirmed by enough speech, dropped by a long enough gap.

        Digital silence (a noise gate between syllables) is neither, up to
        :data:`ZERO_GAP_MS` in a row.
        """
        if frame.level_db <= SILENCE_DB:
            self._zeros += self._frame_ms
            if self._zeros > ZERO_GAP_MS:
                self._state = LISTENING
            return None
        self._zeros = 0
        if self._holds(frame):
            self._voiced += self._frame_ms
            self._gap = 0
            return self._confirm()
        self._gap += self._frame_ms
        if self._gap > ONSET_GAP_MS:
            self._state = LISTENING
        return None

    def _confirm(self) -> Optional[TurnEvent]:
        if self._voiced < self.activity.min_speech_ms:
            return None
        self._state, self.speech_at, self._silence = SPEAKING, self._onset_at, 0
        return TurnEvent(SPEECH_STARTED, self._onset_at)

    def _speak(self, frame: FrameFeatures) -> Optional[TurnEvent]:
        if self._holds(frame):
            self._silence, self._paused = 0, False
        else:
            self._silence += self._frame_ms
        if self._silence >= self._config.end_silence_ms:
            return self._end(SILENCE)
        if self._elapsed - (self.speech_at or 0) >= self._config.max_speech_ms:
            return self._end(MAX_DURATION)
        pause = self._config.pause_ms
        if pause and self._silence >= pause and not self._paused:
            self._paused = True
            return TurnEvent(PAUSED, self._elapsed)
        return None

    def _holds(self, frame: FrameFeatures) -> bool:
        """Whether ``frame`` keeps a sound under way; a frame that does not is the room's,
        which a Robust floor learns from."""
        if self.activity.voiced(frame, self.floor_db, holding=True):
            return True
        if self._floor.learns_during_speech:
            self._room(frame)
        return False

    def _room(self, frame: FrameFeatures) -> None:
        """``frame`` is the room's: the floor follows it, and the activity is shown it."""
        self._floor.follow(frame.level_db)
        self.activity.room(frame)

    def _measure(self, frame: FrameFeatures) -> None:
        """Before speech: how long the sound reached the start level, and how loud it got."""
        if frame.level_db >= self.start_db():
            self._loud += self._frame_ms
        self.peak_db = max(self.peak_db, frame.level_db)

    def _heard_loud(self) -> bool:
        """Whether sound well above the start level lasted long enough to be speech.

        Twice the activity's own minimum speech length, as it has always been (ADR-117): a
        handful of clicks scattered across the whole listen must not add up to a rescue, even
        though a single short word's continuous loud stretch clears it easily.
        """
        return (
            self._loud >= 2 * self.activity.min_speech_ms
            and self.peak_db >= self.start_db() + LOUD_TIMEOUT_DB
        )

    def _end(self, reason: str) -> TurnEvent:
        self._state = DONE
        return TurnEvent(TURN_ENDED, self._elapsed, reason)

    def _timed_out(self) -> Optional[TurnEvent]:
        if self._state in (CALIBRATING, LISTENING) and (
            self._elapsed >= self._config.start_timeout_ms
        ):
            self._state = DONE
            if self._heard_loud():
                return TurnEvent(TURN_ENDED, self._elapsed, LOUD_AT_TIMEOUT)
            return TurnEvent(NO_SPEECH, self._elapsed)
        return None
