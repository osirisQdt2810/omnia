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
* **A minimum speech length**, owned by each :class:`~.activity.VoiceActivity` (its
  ``min_speech_ms``, not a single number here): a click, a cough or a chair is shorter, and is
  not taken for the start of an answer. Robust and AI already tell a voice from noise by its
  colour, steadiness or a model, so they can trust a shorter burst (ADR-122); Standard, loudness
  alone, keeps a longer one to stay sure a click is not a word.
* **A silence duration** (the learner's *end-of-speech silence*, default 1.0 s): only a pause
  that long ends the turn. OpenAI's Realtime API ends a turn after 500 ms of silence, tuned for
  chat, where replies are quick; someone recalling an answer pauses to think, and a pause
  shorter than this is a pause, not the end.
* **A start timeout** (default 6 s): nothing said by then is an empty answer.
* **A hard maximum** (default 60 s) from the start of speech, for the answer that never pauses.

How noise is told from a voice is the learner's choice too (:class:`NoiseHandling`): Standard,
the default, is the energy detector above; Robust adds the sound's colour and steadiness and
keeps learning the room during the answer; AI (stored as ``neural``) asks a voice-activity model,
and listens as Robust whenever it cannot (ADR-149).

Prefix padding (keeping the audio just before speech was detected) needs no number here: the
recording runs from the first moment of listening, so nothing before the detected start is lost.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any, Optional

if TYPE_CHECKING:
    from omnia.core.intelligence.providers.stt.voice_activity import SpeechDetector

#: How long each listen measures the room before it listens for speech.
CALIBRATION_MS = 300
#: A start is abandoned when the sound stops for longer than this before reaching the activity's
#: own minimum speech length (:attr:`~.activity.VoiceActivity.min_speech_ms`): two clicks a
#: second apart are not one word.
ONSET_GAP_MS = 150
#: How far below the start level speech may fall and still count as speech.
HYSTERESIS_DB = 3.0
#: A stream whose first this-many milliseconds are exact digital silence (all-zero samples) is
#: dead, not a quiet room: a real microphone always carries some noise (ADR-099). Long enough
#: for a Bluetooth headset's switch to its call profile, which sends about 1.2 s of zeros
#: before its first sound (ADR-117).
DEAD_INPUT_MS = 2500
#: A headset's noise gate sends exact digital silence between syllables. Inside a candidate
#: start such frames neither confirm nor drop it, up to this long in a row (ADR-117).
ZERO_GAP_MS = 600
#: A listen that reaches its start timeout without a confirmed start, but whose loudest sound
#: was at the start level or above for twice the activity's own minimum speech length in all,
#: and whose peak was this far above the start level, ends as a turn and is transcribed, rather
#: than reported as nothing said (ADR-117, ADR-122): a short word's own continuous loud stretch
#: clears it easily, while a handful of clicks scattered across the listen still do not add up
#: to it.
LOUD_TIMEOUT_DB = 12.0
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


#: How a listen tells a voice from noise (the stored values of "Noise handling").
STANDARD = "standard"
ROBUST = "robust"
NEURAL = "neural"
#: In the order the setting offers them.
NOISE_MODES = (STANDARD, ROBUST, NEURAL)
#: A voice-activity model's speech probability at or above which a frame is voice, unless set.
SPEECH_THRESHOLD = 0.5


@dataclass(frozen=True)
class NoiseHandling:
    """How a listen tells a voice from noise.

    Attributes:
        mode: :data:`STANDARD` (the energy detector), :data:`ROBUST` or :data:`NEURAL`; an
            unknown one reads as standard.
        strictness: Robust's voice strictness (``low`` / ``medium`` / ``high``).
        vad_provider: AI: the endpoint serving the voice-activity model.
        vad_model: AI: that model.
        vad_mode: AI: where the endpoint runs it (``cpu`` / ``gpu`` / ``""``).
        speech_threshold: AI: the speech probability a frame needs to be voice.
        detector: AI: that model, ready to listen; the listener fills it in as a listen
            starts (:class:`~.activity.neural.SpeechSource`). None: listened as Robust.
    """

    mode: str = STANDARD
    strictness: str = MEDIUM
    vad_provider: str = ""
    vad_model: str = ""
    vad_mode: str = ""
    speech_threshold: float = SPEECH_THRESHOLD
    detector: Optional[SpeechDetector] = field(default=None, compare=False)

    @classmethod
    def from_settings(cls, settings: Any) -> NoiseHandling:
        """What a settings object asks for (Voice Answer's ``noise_handling``,
        ``voice_strictness``, ``vad_choice()`` and ``speech_threshold``); a missing one is
        its default, so a caller without them listens as it always did."""
        choose = getattr(settings, "vad_choice", None)
        choice = choose() if choose is not None else None
        return cls(
            mode=str(getattr(settings, "noise_handling", STANDARD)),
            strictness=str(getattr(settings, "voice_strictness", MEDIUM)),
            vad_provider=choice.provider if choice else "",
            vad_model=choice.model if choice else "",
            vad_mode=choice.mode if choice else "",
            speech_threshold=float(
                getattr(settings, "speech_threshold", SPEECH_THRESHOLD)
            ),
        )


@dataclass(frozen=True)
class Endpointing:
    """One hands-free listen's timings, in milliseconds of audio, and its sensitivity.

    Attributes:
        start_timeout_ms: Nothing said by then: the answer is empty.
        end_silence_ms: A pause this long after speech ends the turn.
        max_speech_ms: The longest an answer runs, from the start of speech.
        sensitivity: The stored sensitivity (:data:`SENSITIVITIES`).
        calibration_ms: How long the room is measured first.
        noise: How a voice is told from noise.
        pause_ms: Each pause this long after speech is reported while the turn goes on (an
            interim pass hears the take so far at it); 0: none is. Never a setting.
    """

    start_timeout_ms: int = 6000
    end_silence_ms: int = 1200
    max_speech_ms: int = 60_000
    sensitivity: str = MEDIUM
    calibration_ms: int = CALIBRATION_MS
    noise: NoiseHandling = field(default_factory=NoiseHandling)
    pause_ms: int = 0

    @classmethod
    def from_settings(cls, settings: Any) -> Endpointing:
        """The timings a settings object asks for (seconds there, milliseconds here).

        ``settings`` has ``start_timeout_seconds``, ``end_silence_seconds``,
        ``max_duration_seconds`` and ``sensitivity`` (Voice Answer's ``VoiceAnswerSettings``),
        and its noise handling (:meth:`NoiseHandling.from_settings`); typed loosely so this
        seam imports no feature's settings model.
        """
        return cls(
            start_timeout_ms=_ms(settings.start_timeout_seconds),
            end_silence_ms=_ms(settings.end_silence_seconds),
            max_speech_ms=_ms(settings.max_duration_seconds),
            sensitivity=str(settings.sensitivity),
            noise=NoiseHandling.from_settings(settings),
        )

    @property
    def levels(self) -> Sensitivity:
        """The levels :attr:`sensitivity` stands for."""
        return sensitivity(self.sensitivity)


def _ms(seconds: float) -> int:
    return max(0, round(float(seconds) * 1000))
