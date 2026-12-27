"""The sounds of the words that were said, against the line's (:class:`Sounds`, pure).

A sounds model writes down what it heard; :class:`~omnia.core.intelligence.speech.pronunciation.
phonemes.SoundComparison` lines that up with what the line should sound like. Both can be wrong, so
the page always shows it as "about". A word that was not heard at all is Completeness's business
and is left out here; so is the vowel of a little word ("and", "to"), which is said shorter inside
a sentence than a dictionary writes it, and so are differences no listener would call wrong
(:data:`Sounds.ALIKE`): two accents, or two ways of writing one sound.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import ClassVar, Optional

from omnia.core.intelligence.speech.pronunciation.alignment import (
    MISSING,
    SUBSTITUTED,
)
from omnia.core.intelligence.speech.pronunciation.phonemes import SoundCheck, SoundDiff
from omnia.core.language.spelling import WordMatch
from omnia.plugins.samples.sample.movie_listening.scene.writing import SpokenIpa
from omnia.plugins.samples.sample.movie_listening.shadowing.measuring.line import (
    SpokenLine,
)


@dataclass(frozen=True)
class Slip:
    """One sound of a word heard as another, or not heard (``heard`` is ``""``)."""

    word: int
    expected: str
    heard: str


@dataclass(frozen=True)
class Sounds:
    """How many sounds of the words said were heard.

    Attributes:
        of: How many they have.
        slips: Those that were not heard as they should sound, in order.
    """

    of: int
    slips: tuple[Slip, ...] = ()

    #: Expected and heard: the American flap (*water*), "cot" and "caught", a weak vowel, a final
    #: "r" that is not said in Britain (heard as nothing), and a long "o".
    ALIKE: ClassVar[frozenset[tuple[str, str]]] = frozenset(
        {
            ("t", "d"),
            ("ɔː", "ɑː"),
            ("ɑː", "ɔː"),
            ("ə", "ɪ"),
            ("ɪ", "ə"),
            ("ə", "ʌ"),
            ("ʌ", "ə"),
            ("ə", "ɛ"),
            ("iə", "ə"),
            ("oʊ", "oː"),
            ("ɹ", ""),
        }
    )
    _VOWELS: ClassVar[frozenset[str]] = frozenset("aeiouæɑɒɔəɚɛɜɝɪʊʌɐᵻ")

    @classmethod
    def of_check(
        cls, line: SpokenLine, match: WordMatch, check: SoundCheck
    ) -> Optional[Sounds]:
        """The sounds of ``check`` that belong to words of ``line`` that were said; None: the
        check knows the sounds of none of them."""
        rows = WordMatch.compare(line.words, [row.word for row in check.words]).given
        many, slips = 0, []
        for i, places in enumerate(rows):
            if places is None or not match.ok[i]:
                continue
            for row in check.words[places[0] : places[1] + 1]:
                many += len(row.expected)
                slips += [
                    Slip(i, diff.expected, diff.heard)
                    for diff in row.diffs
                    if cls._counts(diff, line.words[i])
                ]
        return cls(many, tuple(slips)) if many else None

    @classmethod
    def _counts(cls, diff: SoundDiff, word: str) -> bool:
        if diff.op not in (SUBSTITUTED, MISSING):
            return False
        if (diff.expected, diff.heard) in cls.ALIKE:
            return False
        return not (SpokenIpa.weak(word) and diff.expected[:1] in cls._VOWELS)

    @property
    def got(self) -> int:
        """How many were heard as they should sound."""
        return max(0, self.of - len(self.slips))

    @property
    def share(self) -> float:
        """0 to 1."""
        return self.got / self.of
