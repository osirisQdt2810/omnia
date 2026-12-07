"""Lining up what was expected with what was heard, word by word (pure).

:class:`WordAligner` is a word-level edit distance (Levenshtein) with its path kept: each step is
a word heard as expected (``match``), heard as another word (``sub``), not heard (``miss``) or
heard with nothing expected there (``extra``). A substitution costs less than a miss plus an
extra, so "I taught so" against "I thought so" lines up as one word heard wrong, not as one word
missing and another added; and a substitution between similar words costs less than between
unrelated ones, so "pay off now" heard as "pay of" pairs "off" with "of" and misses "now".
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from difflib import SequenceMatcher
from typing import Optional

from omnia.core.intelligence.speech.pronunciation.words import SpokenWords, Token

MATCH = "match"
SUBSTITUTED = "sub"
MISSING = "miss"
EXTRA = "extra"
#: The longest answer lined up, in words, on each side. The table is the product of the two
#: lengths; a model answer of a few paragraphs fits, a pasted essay is cut.
MAX_WORDS = 400
#: Edit costs, in tenths so the table stays exact integers: a word missing or extra costs a
#: whole word; a substitution one to one and a half, the more alike the two words the less.
_INDEL = 10
_SUB_BASE = 10
_SUB_SPREAD = 5


@dataclass(frozen=True)
class AlignedPair:
    """One step of an alignment.

    Attributes:
        op: :data:`MATCH`, :data:`SUBSTITUTED`, :data:`MISSING` or :data:`EXTRA`.
        expected: The expected token (None for an extra word).
        heard: The heard token (None for a missing word).
    """

    op: str
    expected: Optional[Token] = None
    heard: Optional[Token] = None


@dataclass(frozen=True)
class Alignment:
    """Every step from the first word to the last, in order."""

    pairs: tuple[AlignedPair, ...] = ()

    def mismatched(self) -> set[int]:
        """The expected positions (``Token.source``) heard wrong or not at all."""
        return {
            pair.expected.source
            for pair in self.pairs
            if pair.expected is not None and pair.op != MATCH
        }

    def heard_differently(self) -> set[int]:
        """The heard words (``Token.source``) that were not the expected word there."""
        return {
            pair.heard.source
            for pair in self.pairs
            if pair.heard is not None and pair.op != MATCH
        }

    @property
    def matched(self) -> int:
        """How many expected words were heard as expected."""
        return sum(1 for pair in self.pairs if pair.op == MATCH)

    @property
    def expected_count(self) -> int:
        """How many words were expected."""
        return sum(1 for pair in self.pairs if pair.expected is not None)


class WordAligner:
    """Aligns two token lists with the fewest word edits.

    Args:
        words: Decides when two tokens are the same word.
    """

    def __init__(self, words: SpokenWords) -> None:
        self._words = words

    def align(self, expected: Sequence[Token], heard: Sequence[Token]) -> Alignment:
        """The cheapest path from ``expected`` to ``heard`` (each cut to :data:`MAX_WORDS`)."""
        want, got = list(expected[:MAX_WORDS]), list(heard[:MAX_WORDS])
        # Each pair's substitution cost once (once per distinct pair of words): the table and
        # the walk back both read it.
        known: dict[tuple[str, str], int] = {}
        sub = [[self._sub(w, g, known) for g in got] for w in want]
        cost = self._table(sub, len(want), len(got))
        pairs: list[AlignedPair] = []
        i, j = len(want), len(got)
        # Backwards from the corner; a diagonal step is preferred on a tie, so equal-cost paths
        # pair words up rather than reporting them as missing and extra.
        while i or j:
            if i and j and cost[i][j] == cost[i - 1][j - 1] + sub[i - 1][j - 1]:
                op = MATCH if sub[i - 1][j - 1] == 0 else SUBSTITUTED
                pairs.append(AlignedPair(op, want[i - 1], got[j - 1]))
                i, j = i - 1, j - 1
            elif i and cost[i][j] == cost[i - 1][j] + _INDEL:
                pairs.append(AlignedPair(MISSING, want[i - 1], None))
                i -= 1
            else:
                pairs.append(AlignedPair(EXTRA, None, got[j - 1]))
                j -= 1
        return Alignment(tuple(reversed(pairs)))

    @staticmethod
    def _table(sub: list[list[int]], rows: int, cols: int) -> list[list[int]]:
        cost = [[0] * (cols + 1) for _ in range(rows + 1)]
        for i in range(rows + 1):
            cost[i][0] = i * _INDEL
        for j in range(cols + 1):
            cost[0][j] = j * _INDEL
        for i in range(1, rows + 1):
            for j in range(1, cols + 1):
                cost[i][j] = min(
                    cost[i - 1][j - 1] + sub[i - 1][j - 1],
                    cost[i - 1][j] + _INDEL,
                    cost[i][j - 1] + _INDEL,
                )
        return cost

    def _sub(
        self, expected: Token, heard: Token, known: dict[tuple[str, str], int]
    ) -> int:
        pair = (expected.key, heard.key)
        if pair not in known:
            if self._words.same(expected, heard):
                known[pair] = 0
            else:
                alike = SequenceMatcher(None, *pair).ratio()
                known[pair] = _SUB_BASE + round((1 - alike) * _SUB_SPREAD)
        return known[pair]
