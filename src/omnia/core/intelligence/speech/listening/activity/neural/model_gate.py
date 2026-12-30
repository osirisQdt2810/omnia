"""AI noise handling: a voice-activity model says which sound is speech, else Robust does.

Each frame's audio goes to the model as it arrives, and the frame waits here until the model has
judged it (:meth:`ModelGate.judged`), usually two or three frames later; the detector then reads it as if
it had just come, so nothing said is lost while the model is asked, or while it loads: the frames
that waited are read at once when it answers.

A frame is voice when the model hears speech in it, at least as sure as the learner's "How sure
speech must be" (:data:`RELEASE` less to carry speech on, as the model's authors use it: it dips
between syllables), and it is no more than :data:`QUIET_DB` under the least level the Sensitivity
asks of any voice, as in a silent room. It need not stand out from the room, as loudness alone must: a soft word over a microphone's
own hiss is a few decibels above it, and the model is sure of it. So a word said while the room is
still being measured counts too.

**It never costs a listen.** With no model, one that does not answer within
:data:`START_PATIENCE_MS` of audio, one that then falls :data:`PATIENCE_MS` behind, or a stream that
breaks, the rest of the listen, the frames that waited first, is judged as Robust, which has
followed every frame meanwhile; :attr:`ModelGate.fell_back` says why.
"""

from __future__ import annotations

from array import array
from collections import deque
from collections.abc import Iterator
from typing import Optional

from omnia.core.intelligence.providers.stt.voice_activity import (
    SpeechDetector,
    SpeechTrack,
)
from omnia.core.intelligence.speech.listening.activity.activity import VoiceActivity
from omnia.core.intelligence.speech.listening.activity.registry import (
    register_activity,
)
from omnia.core.intelligence.speech.listening.activity.robust import VoiceScore
from omnia.core.intelligence.speech.listening.activity.standard import EnergyGate
from omnia.core.intelligence.speech.listening.endpointing import (
    HYSTERESIS_DB,
    NEURAL,
    Endpointing,
)
from omnia.core.intelligence.speech.listening.features import FRAME_MS, FrameFeatures
from omnia.core.intelligence.speech.listening.noise.floor import FLOOR_MIN_DB
from omnia.core.language.i18n import Text, tr

#: Speech shorter than this, in total, is not the start of an answer: Robust's own (ADR-122).
MIN_SPEECH_MS = VoiceScore.min_speech_ms
#: How much less sure the model may be for speech to go on than to start.
RELEASE = 0.15
#: How far under the Sensitivity's own least level the voice may be: that level keeps out a room
#: that loudness alone would take for a voice, and here the model says what a voice is. The same
#: word, said twice, comes to a headset's microphone some 5 dB apart. What is left keeps out a
#: voice across the room.
QUIET_DB = 8.0
#: How much audio may wait until the model has caught up with the microphone: it may have to be
#: loaded, and this computer's omnia-infer started (about two seconds), and then it judges all
#: that waited. Nothing is lost meanwhile.
START_PATIENCE_MS = 3000
#: How far behind the audio the model may fall after that before it is given up.
PATIENCE_MS = 600
_FULL = 32767

NO_MODEL = Text("no model is set up for it", "chưa có model nào cho việc này")
TOO_SLOW = Text("the model does not answer in time", "model không trả lời kịp")


@register_activity
class ModelGate(VoiceActivity):
    """Voice is loud and the model hears speech (see the module docstring).

    Args:
        gate: The energy gate (the Sensitivity's levels).
        robust: Judges when the model cannot.
        detector: The voice-activity model; None: there is none.
        threshold: How sure the model must be that a frame is speech (0 to 1).
        frame_ms: How long each frame is.
    """

    id = NEURAL
    label = Text("AI", "AI")
    min_speech_ms = MIN_SPEECH_MS
    needs_samples = True
    needs_spectrum = VoiceScore.needs_spectrum
    learns_floor_during_speech = VoiceScore.learns_floor_during_speech

    def __init__(
        self,
        gate: EnergyGate,
        robust: VoiceScore,
        detector: Optional[SpeechDetector],
        threshold: float,
        frame_ms: int = FRAME_MS,
    ) -> None:
        self._gate = gate
        self._robust = robust
        self._detector = detector
        self._threshold = threshold
        self._frame_ms = frame_ms
        self._track: Optional[SpeechTrack] = None
        self._waiting: deque[FrameFeatures] = deque()
        #: Frames handed to the detector so far: where the next one stands in the audio.
        self._read = 0
        #: The model keeps up with the microphone (it may have had to load first).
        self._caught_up = False
        #: The model's word on the frame being read; None: Robust's word counts.
        self._speech: Optional[float] = None
        self._fell_back = tr(NO_MODEL) if detector is None else ""

    @classmethod
    def build(cls, endpointing: Endpointing) -> ModelGate:
        noise = endpointing.noise
        return cls(
            EnergyGate.build(endpointing),
            VoiceScore.build(endpointing),
            noise.detector,
            noise.speech_threshold,
        )

    @property
    def fell_back(self) -> str:
        return self._fell_back

    @property
    def trusts_loudness(self) -> bool:
        return bool(self._fell_back)

    def start_db(self, floor_db: float) -> float:
        if self._fell_back:
            return self._gate.start_db(floor_db)
        return self._gate.start_db(FLOOR_MIN_DB) - QUIET_DB

    def judged(self, frame: FrameFeatures) -> Iterator[FrameFeatures]:
        self._waiting.append(frame)
        if not self._fell_back:
            self._send(frame)
        while self._waiting:
            if self._fell_back:
                self._speech = None
            elif (speech := self._verdict()) is not None:
                self._speech = speech
            elif self._gives_up():
                continue
            else:
                return
            self._read += 1
            yield self._waiting.popleft()

    def _loud_enough(self, frame: FrameFeatures, *, holding: bool) -> bool:
        """Whether ``frame`` reaches the least level a voice the model hears needs."""
        least = self.start_db(FLOOR_MIN_DB) - (HYSTERESIS_DB if holding else 0.0)
        return frame.level_db >= least

    def voiced(self, frame: FrameFeatures, floor_db: float, *, holding: bool) -> bool:
        # Robust follows every frame, so it can take over at any one.
        robust = self._robust.voiced(frame, floor_db, holding=holding)
        if self._speech is None:
            return robust
        limit = self._threshold - (RELEASE if holding else 0.0)
        return self._speech >= limit and self._loud_enough(frame, holding=holding)

    def knows_speech(self, frame: FrameFeatures) -> bool:
        return (
            self._speech is not None
            and self._speech >= self._threshold
            and self._loud_enough(frame, holding=False)
        )

    def room(self, frame: FrameFeatures) -> None:
        self._robust.room(frame)

    def close(self) -> None:
        if self._track is not None:
            self._track.close()

    # --- the model -------------------------------------------------------------------------
    def _send(self, frame: FrameFeatures) -> None:
        if not frame.samples or self._detector is None:
            return
        if self._track is None:
            self._track = self._detector.listen(frame.sample_rate)
        self._track.feed(
            array(
                "h",
                (int(max(-1.0, min(1.0, value)) * _FULL) for value in frame.samples),
            ).tobytes()
        )

    def _verdict(self) -> Optional[float]:
        """How likely the next waiting frame is speech, the most of the windows it touches;
        None while one of them is not judged."""
        track = self._track
        if track is None or not (window := track.window_ms):
            return None
        starts = self._read * self._frame_ms
        first = int(starts // window)
        last = int((starts + self._frame_ms - 1) // window)
        heard = track.probabilities
        return max(heard[first : last + 1]) if last < len(heard) else None

    def _gives_up(self) -> bool:
        """Whether the model is given up now: it failed, or too much audio waits for it."""
        track = self._track
        if track is not None and track.failure:
            self._fell_back = track.failure
            return True
        behind = len(self._waiting) * self._frame_ms
        if track is not None and track.probabilities and behind <= PATIENCE_MS:
            self._caught_up = True
        if behind <= (PATIENCE_MS if self._caught_up else START_PATIENCE_MS):
            return False
        self._fell_back = tr(TOO_SLOW)
        self.close()
        return True
