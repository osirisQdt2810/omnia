"""Words written joined or apart: one word for several, or several for one (pure).

A speech model writes a compound as it pleases: "lobsterpot" for "lobster pot", "ice cream"
for "icecream", "pom pom" for "pom-pom" (the cleaner splits at a hyphen, so "pom-pom" is two
words already). Compared word by word, "lobsterpot" against "lobster" scores 0.70 and "pot"
pairs with nothing. :class:`SpanScorer` scores a run of up to :data:`MAX_SPAN` consecutive
expected words against ONE heard word, or one expected word against a run of heard words, on
the runs written together (spaces, hyphens and apostrophes count for nothing), with the same
:class:`~.similarity.TokenScorer` as a single word. So a mishearing still counts across the
join: "losterpot" for "lobster pot" scores 0.90, while "pom pon" for "pom-pom" (0.83) does
not reach the default Word match.

A run is tried beside the single words, never instead of them: the alignments that use it
(:mod:`..strategies`, :mod:`..judging.line_up`) keep the line-up that earns the most, and a
word said exactly as written still pairs one to one.

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

from collections.abc import Sequence

from omnia.plugins.reviewing.voice_answer.matching.tokens.similarity import TokenScorer

#: The most words one side of a joined pair may hold ("ice cream cone" for "icecreamcone").
MAX_SPAN = 3
#: Under this share of the other side's letters, one side is not the other written together.
MIN_LENGTH_SHARE = 0.4


class SpanScorer:
    """Scores runs of words written together, on a word scorer.

    Args:
        scorer: How alike two words are (spelling, forms, sound).
        max_span: The most words a run may hold.
    """

    def __init__(self, scorer: TokenScorer, max_span: int = MAX_SPAN) -> None:
        self._scorer = scorer
        runs = range(2, max(max_span, 1) + 1)
        #: ``(expected words, heard words)`` of each pair worth trying, one to one first.
        self.shapes: tuple[tuple[int, int], ...] = (
            (1, 1),
            *((1, n) for n in runs),
            *((n, 1) for n in runs),
        )

    def score(self, expected: Sequence[str], heard: Sequence[str]) -> float:
        """0..1: how alike ``expected`` and ``heard`` are, each run written as one word.

        One word against one is the word scorer's own score. A run scores 0 when:

        * it holds a number: "2 5" is two numbers, never 25 (the cleaner already writes
          "twenty five" as "25");
        * its length is too far from the other side's (:data:`MIN_LENGTH_SHARE`);
        * one of its words alone is at least as close to the other side: "customer" said for
          "customer on" is that word with "on" left out, not the two written together.
        """
        if len(expected) == 1 and len(heard) == 1:
            return self._scorer.score(expected[0], heard[0])
        if any(word.isdigit() for word in (*expected, *heard)):
            return 0.0
        joined, said = "".join(expected), "".join(heard)
        shorter, longer = sorted((len(joined), len(said)))
        if not shorter or shorter < MIN_LENGTH_SHARE * longer:
            return 0.0
        together = self._scorer.score_run(expected, heard)
        alone = (
            [self._scorer.score_run((word,), heard) for word in expected]
            if len(heard) == 1
            else [self._scorer.score_run(expected, (word,)) for word in heard]
        )
        return together if together > max(alone) else 0.0
