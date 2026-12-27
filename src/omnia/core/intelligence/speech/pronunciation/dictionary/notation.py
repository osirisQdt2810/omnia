"""The packed dictionary's one-letter sounds, printed as IPA (:class:`PrintedIpa`, pure).

A learner reads ``/bɪˈhaɪnd/``: diphthongs and affricates in two letters, the stress before its
syllable, and none on a word of one syllable; a secondary stress is left out. The file holds ``bɪhI!nd`` (:mod:`.lookup`).
"""

from __future__ import annotations

from collections.abc import Mapping
from types import MappingProxyType
from typing import ClassVar

PRIMARY, SECONDARY = "!", ","


class PrintedIpa:
    """Writes one pronunciation of the packed file as IPA."""

    #: The table for a string's ``translate`` that takes the stress off.
    NO_STRESS: ClassVar[dict[int, None]] = {ord(PRIMARY): None, ord(SECONDARY): None}
    _MARKS: ClassVar[Mapping[str, str]] = MappingProxyType(
        {PRIMARY: "ˈ", SECONDARY: ""}
    )
    _VOWELS: ClassVar[frozenset[str]] = frozenset("ɑæʌɔWIɛɚAɪiOYʊu")
    _PRINTED: ClassVar[Mapping[str, str]] = MappingProxyType(
        {"W": "aʊ", "I": "aɪ", "A": "eɪ", "O": "oʊ", "Y": "ɔɪ", "ʧ": "tʃ", "ʤ": "dʒ"}
        | {"ɹ": "r"}
    )
    #: A vowel that is another one without stress: "a*bout*", "bett*er*".
    _WEAK: ClassVar[Mapping[str, str]] = MappingProxyType({"ʌ": "ə"})
    _STRONG: ClassVar[Mapping[str, str]] = MappingProxyType({"ɚ": "ɝ"})
    #: What an English syllable may begin with, beyond one consonant.
    _ONSETS: ClassVar[frozenset[str]] = frozenset(
        [
            "pl",
            "pɹ",
            "pj",
            "bl",
            "bɹ",
            "bj",
            "tɹ",
            "tw",
            "dɹ",
            "dw",
            "kl",
            "kɹ",
            "kw",
            "kj",
            "ɡl",
            "ɡɹ",
            "ɡw",
            "fl",
            "fɹ",
            "fj",
            "θɹ",
            "θw",
            "ʃɹ",
            "hj",
            "mj",
            "vj",
            "sp",
            "st",
            "sk",
            "sl",
            "sm",
            "sn",
            "sw",
            "sf",
            "spl",
            "spɹ",
            "stɹ",
            "skɹ",
            "skw",
        ]
    )

    @classmethod
    def of(cls, sounds: str) -> str:
        """``sounds`` (one letter a sound, stress after its vowel) as printed IPA."""
        bare = [s for s in sounds if s not in cls._MARKS]
        stress: dict[int, str] = {}
        at = -1
        for symbol in sounds:
            if symbol in cls._MARKS:
                stress[at] = symbol
            else:
                at += 1
        vowels = [i for i, symbol in enumerate(bare) if symbol in cls._VOWELS]
        marks = {
            cls._onset(bare, vowel): cls._MARKS[stress[vowel]]
            for vowel in vowels
            if vowel in stress and len(vowels) > 1
        }
        return "".join(
            marks.get(i, "") + cls._letter(symbol, i in stress)
            for i, symbol in enumerate(bare)
        )

    @classmethod
    def _letter(cls, symbol: str, stressed: bool) -> str:
        other = cls._STRONG if stressed else cls._WEAK
        return cls._PRINTED.get(symbol, other.get(symbol, symbol))

    @classmethod
    def _onset(cls, sounds: list[str], vowel: int) -> int:
        """Where the syllable of ``vowel`` begins: as many consonants before it as an English
        syllable may begin with, and never the ``ŋ`` that ends one."""
        first = vowel
        while first > 0 and sounds[first - 1] not in cls._VOWELS:
            onset = "".join(sounds[first - 1 : vowel])
            if onset == "ŋ" or (len(onset) > 1 and onset not in cls._ONSETS):
                break
            first -= 1
        return first
