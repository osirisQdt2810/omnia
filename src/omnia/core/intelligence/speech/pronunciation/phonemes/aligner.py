"""Lining up the sounds expected with the sounds heard (pure).

Pure: no ``aqt``/``anki``. The same edit distance as the word aligner
(:class:`~omnia.core.intelligence.speech.pronunciation.alignment.WordAligner`), on sounds: each
step is a sound heard as expected (``match``), heard as another (``sub``), not heard (``miss``) or
heard with nothing expected there (``extra``). A swap within vowels, or within consonants, costs
less the nearer the two sounds are (:class:`~.features.PhoneFeatures`), so "serve" heard as
"stove" lines up as /ɜː/ heard as /oʊ/ with an extra /t/, never as a vowel heard as a consonant:
a swap across the two classes costs more than a miss and an extra together.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Optional

from omnia.core.intelligence.speech.pronunciation.alignment import (
    EXTRA,
    MATCH,
    MISSING,
    SUBSTITUTED,
)
from omnia.core.intelligence.speech.pronunciation.phonemes.features import PhoneFeatures
from omnia.core.intelligence.speech.pronunciation.phonemes.inventory import Phone

#: The longest list lined up on each side, in sounds (about a paragraph spoken).
MAX_PHONES = 600
#: Edit costs in whole numbers: a sound missing or extra costs 10; a swap 4 to 9 within one
#: class, the nearer the cheaper; a swap across classes 21, more than a miss plus an extra.
_INDEL = 10
_SUB_NEAR, _SUB_SPREAD = 4, 5
_ACROSS = 2 * _INDEL + 1


@dataclass(frozen=True)
class PhonemePair:
    """One step: :data:`MATCH`, :data:`SUBSTITUTED`, :data:`MISSING` or :data:`EXTRA`, and the
    sounds on each side (None where there is none)."""

    op: str
    expected: Optional[Phone] = None
    heard: Optional[Phone] = None


@dataclass(frozen=True)
class PhonemeAlignment:
    """Every step from the first sound to the last, in order."""

    pairs: tuple[PhonemePair, ...] = ()

    @property
    def matched(self) -> int:
        return sum(1 for pair in self.pairs if pair.op == MATCH)

    @property
    def expected_count(self) -> int:
        return sum(1 for pair in self.pairs if pair.expected is not None)

    def differences(self) -> tuple[PhonemePair, ...]:
        """Every step that is not a match, in order."""
        return tuple(pair for pair in self.pairs if pair.op != MATCH)


class PhonemeAligner:
    """Aligns two lists of sounds with the cheapest edits.

    Args:
        features: How far apart two sounds are.
    """

    def __init__(self, features: Optional[PhoneFeatures] = None) -> None:
        self._features = features or PhoneFeatures()

    def align(
        self, expected: Sequence[Phone], heard: Sequence[Phone]
    ) -> PhonemeAlignment:
        """The cheapest path from ``expected`` to ``heard`` (each cut to :data:`MAX_PHONES`)."""
        want, got = list(expected[:MAX_PHONES]), list(heard[:MAX_PHONES])
        known: dict[tuple[str, str], int] = {}
        sub = [[self._sub(w.key, g.key, known) for g in got] for w in want]
        cost = [[0] * (len(got) + 1) for _ in range(len(want) + 1)]
        for i in range(len(want) + 1):
            cost[i][0] = i * _INDEL
        for j in range(len(got) + 1):
            cost[0][j] = j * _INDEL
        for i in range(1, len(want) + 1):
            for j in range(1, len(got) + 1):
                cost[i][j] = min(
                    cost[i - 1][j - 1] + sub[i - 1][j - 1],
                    cost[i - 1][j] + _INDEL,
                    cost[i][j - 1] + _INDEL,
                )
        pairs: list[PhonemePair] = []
        i, j = len(want), len(got)
        # Backwards from the corner; a diagonal step wins a tie, so sounds pair up rather than
        # being reported as one missing and one extra.
        while i or j:
            if i and j and cost[i][j] == cost[i - 1][j - 1] + sub[i - 1][j - 1]:
                op = MATCH if sub[i - 1][j - 1] == 0 else SUBSTITUTED
                pairs.append(PhonemePair(op, want[i - 1], got[j - 1]))
                i, j = i - 1, j - 1
            elif i and cost[i][j] == cost[i - 1][j] + _INDEL:
                pairs.append(PhonemePair(MISSING, want[i - 1], None))
                i -= 1
            else:
                pairs.append(PhonemePair(EXTRA, None, got[j - 1]))
                j -= 1
        return PhonemeAlignment(tuple(reversed(pairs)))

    def _sub(self, a: str, b: str, known: dict[tuple[str, str], int]) -> int:
        if (a, b) not in known:
            if a == b:
                known[(a, b)] = 0
            elif self._features.is_vowel(a) != self._features.is_vowel(b):
                known[(a, b)] = _ACROSS
            else:
                known[(a, b)] = _SUB_NEAR + round(
                    self._features.distance(a, b) * _SUB_SPREAD
                )
        return known[(a, b)]
