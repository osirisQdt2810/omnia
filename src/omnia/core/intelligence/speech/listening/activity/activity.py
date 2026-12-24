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
"""

from __future__ import annotations

from abc import ABC, abstractmethod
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
            a sound's colour, steadiness or a voice-activity model (Robust, Neural) can trust a
            shorter burst than one that judges loudness alone (Standard), which is what lets a
            short one-syllable word start a turn without mistaking every click for one.
        lag_ms: How late it may call a voice voice, because it judges several frames together:
            loud sound that long just before its first voiced frame is part of the same speech.
        needs_spectrum: Each frame's spectral shape is read for it.
        needs_samples: Each frame's samples are kept for it.
        learns_floor_during_speech: The noise floor keeps learning from the frames it says are
            not voice while speech is under way (Robust), instead of freezing.
    """

    id: ClassVar[str] = ""
    label: ClassVar[str] = ""
    min_speech_ms: ClassVar[int] = 300
    lag_ms: ClassVar[int] = 0
    needs_spectrum: ClassVar[bool] = False
    needs_samples: ClassVar[bool] = False
    learns_floor_during_speech: ClassVar[bool] = False

    @classmethod
    @abstractmethod
    def build(cls, endpointing: Endpointing) -> VoiceActivity:
        """The activity one listen with ``endpointing`` uses."""

    @classmethod
    def unavailable(cls) -> str:
        """Why it cannot be used on this computer now, in the current language; ``""``: it can."""
        return ""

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

    def room(self, frame: FrameFeatures) -> None:
        """``frame`` is the room's (calibrating, or not voice): learn from it if it helps.

        The same frames the noise floor learns from; nothing by default.
        """
        del frame
