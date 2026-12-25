"""What every voice activity answers: is this frame a voice? (pure).

The fourth stage of a listen. The turn detector (:mod:`..turn`) owns the timing — how long a
sound must last to start a turn, how long a silence ends it — and asks a :class:`VoiceActivity`
one question per frame: is this voice, given the room's floor? Each implementation is its own
subpackage beside this contract (``standard/``, ``robust/``, ``neural/``) and registers itself
by the id the "Noise handling" setting stores (:mod:`.registry`).

An implementation may keep state across frames (one instance serves one listen) and says what
it reads beyond the level (:attr:`VoiceActivity.needs_spectrum`,
:attr:`VoiceActivity.needs_samples`), so a listen reads no more than it needs, and which noise
floor it pairs with (:attr:`VoiceActivity.learns_floor_during_speech`). The detector shows it
every frame the floor learns from (:meth:`VoiceActivity.room`), so an activity may judge a
frame against the room's own sound, not only its level (Robust, ADR-117).

An activity that hears a frame's verdict late (a model elsewhere, ADR-149) holds the frame until
it is known: :meth:`VoiceActivity.judged` says which frames the detector may read now, always in
order and each once, so the detector's own time stays the audio's.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Iterable
from typing import TYPE_CHECKING, ClassVar

from omnia.core.intelligence.speech.listening.features import FrameFeatures

if TYPE_CHECKING:
    from omnia.core.intelligence.speech.listening.endpointing import Endpointing


class VoiceActivity(ABC):
    """Says, frame by frame, whether a frame is voice.

    Class attributes:
        id: The stored value of "Noise handling" that picks it (never rename it).
        label: Its name on the setting (a ``Text`` pair).
        min_speech_ms: Speech shorter than this, in total, is a blip (a click, a cough), not the
            start of an answer (ADR-122). Each implementation owns its own: one that also judges
            a sound's colour, steadiness or a voice-activity model (Robust, AI) can trust a
            shorter burst than one that judges loudness alone (Standard), which is what lets a
            short one-syllable word start a turn without mistaking every click for one.
        needs_spectrum: Each frame's spectral shape is read for it.
        needs_samples: Each frame's samples are kept for it.
        learns_floor_during_speech: The noise floor keeps learning from the frames it says are
            not voice while speech is under way (Robust), instead of freezing.
    """

    id: ClassVar[str] = ""
    label: ClassVar[str] = ""
    min_speech_ms: ClassVar[int] = 300
    needs_spectrum: ClassVar[bool] = False
    needs_samples: ClassVar[bool] = False
    learns_floor_during_speech: ClassVar[bool] = False

    @property
    def trusts_loudness(self) -> bool:
        """Whether a sound loud for long enough is worth transcribing though no start was
        confirmed (:data:`~..turn.LOUD_AT_TIMEOUT`): not when a model said it is no speech.
        """
        return True

    @property
    def fell_back(self) -> str:
        """Why it judges by another way than its own now (``""``: it does not), as the end of a
        sentence in the learner's words."""
        return ""

    @classmethod
    @abstractmethod
    def build(cls, endpointing: Endpointing) -> VoiceActivity:
        """The activity one listen with ``endpointing`` uses."""

    @abstractmethod
    def start_db(self, floor_db: float) -> float:
        """The level a sound has to reach to start a turn, over a room at ``floor_db``."""

    @abstractmethod
    def voiced(self, frame: FrameFeatures, floor_db: float, *, holding: bool) -> bool:
        """Whether ``frame`` is voice over a room at ``floor_db``.

        Args:
            frame: The frame's features.
            floor_db: The room's noise floor now.
            holding: A sound is already under way (a candidate start, or speech): the frame
                only has to keep it going, which may be easier than starting one.
        """

    def knows_speech(self, frame: FrameFeatures) -> bool:
        """Whether ``frame`` is speech whatever the room, so a word said while the room is
        still being measured starts the turn: only a model can tell (ADR-141, ADR-149).
        """
        del frame
        return False

    def judged(self, frame: FrameFeatures) -> Iterable[FrameFeatures]:
        """The frames whose verdict is known once ``frame`` has arrived: ``frame`` itself, for
        an activity that needs nothing else. :meth:`voiced` and :meth:`room` are asked about
        each as it is handed out, before the next one."""
        return (frame,)

    def close(self) -> None:  # noqa: B027 - most hold nothing to let go of
        """The listen is over: let go of what it holds. Safe to call again."""

    def room(self, frame: FrameFeatures) -> None:
        """``frame`` is the room's (calibrating, or not voice): learn from it if it helps.

        The same frames the noise floor learns from; nothing by default.
        """
        del frame
