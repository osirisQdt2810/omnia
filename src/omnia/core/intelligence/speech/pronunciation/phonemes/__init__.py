"""The Pronunciation check's Sounds mode: what a phoneme model heard against what the answer
should sound like (ADR-101).

Pure: no ``aqt``/``anki``. Shared by Voice Answer's Pronunciation check and the speech
playground; nothing here grades a card.

Modules:

- ``inventory``: :class:`PhonemeInventory`, :class:`Phone`: an alphabet's symbols as broad IPA.
- ``features``: :class:`PhoneFeatures`: how far apart two sounds are.
- ``aligner``: :class:`PhonemeAligner`: expected sounds against heard ones.
- ``comparison``: :class:`SoundComparison`: the differences, by word, in words.
"""

from __future__ import annotations

from omnia.core.intelligence.speech.pronunciation.phonemes.aligner import (
    PhonemeAligner,
    PhonemeAlignment,
    PhonemePair,
)
from omnia.core.intelligence.speech.pronunciation.phonemes.comparison import (
    SoundCheck,
    SoundComparison,
    SoundDiff,
    WordSounds,
)
from omnia.core.intelligence.speech.pronunciation.phonemes.features import PhoneFeatures
from omnia.core.intelligence.speech.pronunciation.phonemes.inventory import (
    Phone,
    PhonemeInventory,
)

__all__ = [
    "Phone",
    "PhoneFeatures",
    "PhonemeAligner",
    "PhonemeAlignment",
    "PhonemeInventory",
    "PhonemePair",
    "SoundCheck",
    "SoundComparison",
    "SoundDiff",
    "WordSounds",
]
