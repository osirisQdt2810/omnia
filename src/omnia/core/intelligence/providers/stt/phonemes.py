"""What a phoneme model heard: sounds, not words (ADR-101).

Pure: no ``aqt``/``anki``. An omnia-infer phoneme model (capability ``phonemes``, 1.2) answers a
transcription with the IPA it heard, each sound timed, and, for the text the take was meant to
be (``reference_text``), that text's sounds word by word, as its own G2P gives them. Nothing
here compares the two: that is ``speech.pronunciation.phonemes``.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional


@dataclass(frozen=True)
class TimedPhoneme:
    """One sound as the model heard it.

    Attributes:
        symbol: The sound in the model's alphabet (``"oʊ"``).
        start: Seconds from the start of the audio, or None when the reply gives no timing.
        end: Seconds from the start of the audio, or None.
        probability: ``0.0``-``1.0``: how sure the model was, or None when it does not say.
    """

    symbol: str
    start: Optional[float] = None
    end: Optional[float] = None
    probability: Optional[float] = None


@dataclass(frozen=True)
class WordPhonemes:
    """One word of the reference text and the sounds it should have (none: a word the server's
    G2P does not know, such as a name or a number)."""

    word: str
    phonemes: tuple[str, ...] = ()


@dataclass(frozen=True)
class PhonemeTranscript:
    """A phoneme model's answer for one take.

    Attributes:
        phonemes: What it heard, in order.
        reference: The reference text's sounds, word by word (empty without a reference).
        inventory: The alphabet of :attr:`phonemes` (``"espeak-ipa"``, ``"gruut-ipa"``).
        reference_inventory: The alphabet of :attr:`reference` (the same unless the server
            says otherwise).
        model: The model that heard it.
        duration: The audio's length in seconds, when the reply says.
    """

    phonemes: tuple[TimedPhoneme, ...]
    reference: tuple[WordPhonemes, ...] = ()
    inventory: str = ""
    reference_inventory: str = ""
    model: str = ""
    duration: Optional[float] = None

    @property
    def heard(self) -> tuple[str, ...]:
        """The heard sounds' symbols, in order."""
        return tuple(phoneme.symbol for phoneme in self.phonemes)
