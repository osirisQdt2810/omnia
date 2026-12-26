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

While the room is being measured nothing starts a turn, except speech the activity knows whatever
the room (:meth:`~..activity.VoiceActivity.knows_speech`: a model, ADR-149).

Two things a headset does are not taken for silence (ADR-117): exact digital silence between
syllables (its noise gate) neither confirms nor drops a candidate start, up to
:data:`~..endpointing.ZERO_GAP_MS` in a row; and a listen that reaches its start timeout
without a confirmed start but heard sound well above the start level
(:data:`~..endpointing.LOUD_TIMEOUT_DB`, for at least the activity's own
:attr:`~..activity.VoiceActivity.min_speech_ms`) ends as a turn (:data:`LOUD_AT_TIMEOUT`), so
what was said is transcribed instead of lost.

A frame reaches the detector once the activity can judge it (:meth:`TurnDetector.hear`): at once,
except with a model elsewhere, whose verdicts come a little later (ADR-149).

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
#: A sound before the room is measured has to last this many times the usual minimum: the
#: microphone opens with a click, or the end of the card's audio, that a model may half believe.
EARLY_SHARE = 2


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
        # How much of the room was measured: a headset switching to its microphone sends zeros
        # first, which say nothing of it (ADR-141).
        self._measured = 0
        # The sound that may be the start of speech: where it began, how much of it was loud
        # enough, and how long it has been quiet since.
        self._onset_at = 0
        self._needed = self.activity.min_speech_ms
        self._voiced = 0
        self._gap = 0
        self._zeros = 0
        # Before speech: how long the sound was at the start level or above, and its peak.
        self._loud = 0
        self.peak_db = SILENCE_DB
        # Whether the activity judged another way than its own when loudness was last measured.
        self._fell_back = False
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

    def hear(self, frame: FrameFeatures) -> list[TurnEvent]:
        """``frame`` arrived: read every frame the activity can judge now; the events they
        caused, in order."""
        events = []
        for judged in self.activity.judged(frame):
            event = self.feed_frame(judged)
            if event is not None:
                events.append(event)
            if self.done:
                break
        return events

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
        if self._state == SPEAKING:
            return self._speak(frame)
        self._measure(frame)
        if self._state == ONSET:
            event = self._onset(frame)
            if event is not None or self._state == ONSET:
                return event
        elif self.activity.voiced(frame, self.floor_db, holding=False):
            return self._begin(frame_at)
        else:
            self._room(frame)
        return self._timed_out()

    # --- the states -----------------------------------------------------------------------
    def _calibrate(self, frame: FrameFeatures) -> Optional[TurnEvent]:
        if self.activity.knows_speech(frame):
            # A word before the room is measured: its frames are not the room's.
            self._floor.settle()
            self._measure(frame)
            return self._begin(
                self._elapsed - self._frame_ms, EARLY_SHARE * self._min_speech_ms
            )
        self._floor.calibrate(frame.level_db)
        if frame.level_db > SILENCE_DB:
            self.activity.room(frame)
            self._measured += self._frame_ms
        if self._measured >= self._config.calibration_ms:
            self._floor.settle()
            self._state = LISTENING
        return self._timed_out()

    @property
    def _min_speech_ms(self) -> int:
        return self.activity.min_speech_ms

    def _begin(self, at_ms: int, needs_ms: int = 0) -> Optional[TurnEvent]:
        """A sound that may be the start of speech began at ``at_ms``; ``needs_ms`` of it
        confirm it (0: the activity's own minimum)."""
        self._needed = needs_ms or self._min_speech_ms
        self._state, self._onset_at, self._voiced = ONSET, at_ms, self._frame_ms
        self._gap = self._zeros = 0
        return self._confirm()

    def _drop(self) -> None:
        """It was a blip: listen on, or go on measuring the room it interrupted."""
        measured = self._measured >= self._config.calibration_ms
        self._state = LISTENING if measured else CALIBRATING

    def _onset(self, frame: FrameFeatures) -> Optional[TurnEvent]:
        """A candidate start: confirmed by enough speech, dropped by a long enough gap.

        Digital silence (a noise gate between syllables) is neither, up to
        :data:`ZERO_GAP_MS` in a row.
        """
        if frame.level_db <= SILENCE_DB:
            self._zeros += self._frame_ms
            if self._zeros > ZERO_GAP_MS:
                self._drop()
            return None
        self._zeros = 0
        if self._holds(frame):
            self._voiced += self._frame_ms
            self._gap = 0
            return self._confirm()
        self._gap += self._frame_ms
        if self._gap > ONSET_GAP_MS:
            self._drop()
        return None

    def _confirm(self) -> Optional[TurnEvent]:
        if self._voiced < self._needed:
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
        """Before speech: how long the sound reached the start level, and how loud it got.

        Anew once the activity gives its model up: its start level is another from then on, and
        what reached the model's says nothing about it.
        """
        if bool(self.activity.fell_back) != self._fell_back:
            self._fell_back = not self._fell_back
            self._loud, self.peak_db = 0, SILENCE_DB
        if frame.level_db >= self.start_db():
            self._loud += self._frame_ms
        self.peak_db = max(self.peak_db, frame.level_db)

    def _heard_loud(self) -> bool:
        """Whether sound well above the start level lasted long enough to be speech.

        Twice the activity's own minimum speech length, as it has always been (ADR-117): a
        handful of clicks scattered across the whole listen must not add up to a rescue, even
        though a single short word's continuous loud stretch clears it easily. Never against a
        model that heard no speech in it (:attr:`~..activity.VoiceActivity.trusts_loudness`).
        """
        return (
            self.activity.trusts_loudness
            and self._loud >= 2 * self._min_speech_ms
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
