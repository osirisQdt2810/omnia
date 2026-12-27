"""Which words of a line were given, in order (:class:`WordMatch`, pure)."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import ClassVar, Optional, Union

from omnia.core.language.spelling.written import WrittenWord


@dataclass(frozen=True)
class WordMatch:
    """A line held against what was written or said.

    Attributes:
        ok: For each word of the line whether it was given; None for a mark ("—"), which nobody
            says.
        extra: Whether something was given that belongs to no word.
        given: For each word of the line, the first and the last given word that stand for it, by
            their places; None for a word that was not given, and for the second of two words
            given as one ("he is" said "he's").
    """

    #: How many words each side may give up for one another: "he's" for "he is", "lamp post" for
    #: "lamppost", "<b>so</b>" for "b so b".
    _SPANS: ClassVar[tuple[tuple[int, int], ...]] = ((1, 1), (1, 2), (2, 1), (1, 3))

    ok: tuple[Optional[bool], ...]
    extra: bool = False
    given: tuple[Optional[tuple[int, int]], ...] = ()

    @property
    def got(self) -> int:
        """How many words were given."""
        return sum(1 for ok in self.ok if ok)

    @property
    def of(self) -> int:
        """How many could be."""
        return sum(1 for ok in self.ok if ok is not None)

    @classmethod
    def compare(
        cls, line: Sequence[str], given: Union[str, Sequence[str]]
    ) -> WordMatch:
        """``given``, a text or its words, held against the words of ``line``: the most of them
        that stand in it in their order."""
        at = [i for i, word in enumerate(line) if WrittenWord.forms(word)]
        asked = [line[i] for i in at]
        words = given.split() if isinstance(given, str) else list(given)
        places = [j for j, word in enumerate(words) if WrittenWord.forms(word)]
        said = [words[j] for j in places]
        best = cls._table(asked, said)
        ok: list[Optional[bool]] = [None] * len(line)
        by: list[Optional[tuple[int, int]]] = [None] * len(line)
        for i in at:
            ok[i] = False
        i = j = used = 0
        while i < len(asked) and j < len(said):
            span = cls._span(asked, said, i, j, best)
            if span is not None:
                for n in range(span[0]):
                    ok[at[i + n]] = True
                by[at[i]] = (places[j], places[j + span[1] - 1])
                used += span[1]
                i, j = i + span[0], j + span[1]
            elif best[i][j + 1] >= best[i + 1][j]:
                j += 1
            else:
                i += 1
        return cls(tuple(ok), used < len(said), tuple(by))

    @classmethod
    def _table(cls, asked: list[str], said: list[str]) -> list[list[int]]:
        """How many words can still be matched from each pair of places."""
        best = [[0] * (len(said) + 1) for _ in range(len(asked) + 1)]
        for i in range(len(asked) - 1, -1, -1):
            for j in range(len(said) - 1, -1, -1):
                best[i][j] = max(
                    best[i + 1][j],
                    best[i][j + 1],
                    *(
                        a + best[i + a][j + b]
                        for a, b in cls._SPANS
                        if cls._meet(asked[i : i + a], said[j : j + b], a, b)
                    ),
                )
        return best

    @classmethod
    def _span(
        cls, asked: list[str], said: list[str], i: int, j: int, best: list[list[int]]
    ) -> Optional[tuple[int, int]]:
        """The words that meet here and lose nothing after, or None."""
        for a, b in cls._SPANS:
            if (
                cls._meet(asked[i : i + a], said[j : j + b], a, b)
                and a + best[i + a][j + b] == best[i][j]
            ):
                return a, b
        return None

    @classmethod
    def _meet(cls, asked: list[str], said: list[str], a: int, b: int) -> bool:
        if len(asked) < a or len(said) < b:
            return False
        return bool(cls._run(asked) & cls._run(said))

    @staticmethod
    def _run(words: list[str]) -> frozenset[str]:
        """Every form of words said one after another."""
        runs = frozenset({""})
        for word in words:
            forms = WrittenWord.forms(word)
            runs = frozenset(run + form for run in runs for form in forms)
        return runs
