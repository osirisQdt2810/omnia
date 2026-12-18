"""A phrase or sentence target, aligned over what was said (pure).

:class:`PhraseAlignment` runs a semi-global alignment (Smith–Waterman-style local on the
transcript, global on the target) of the target's words over the transcript's:

* order is kept: the target's words must appear in the transcript in their order;
* a transcript word left out of the alignment inside it (a false start, a repeat) costs
  little (:data:`INSERTION`); words before and after it cost nothing;
* a target word not said costs :data:`DELETION`;
* two words pair when they score the request's ``word_match`` (:data:`~...tokens.ACCEPT` by
  default) or more (spelling and sound), and
  the pair earns its score;
* so do a run of target words and one transcript word, or one target word and a run of
  transcript words, written together (:class:`~...tokens.SpanScorer`: "lobsterpot" for
  "lobster pot", "ice cream" for "icecream"); each target word the pair covers earns its score.

From the best alignment come the **coverage** (target words matched ÷ target words) and the
**extra-token ratio** (transcript words not matched ÷ target words). The phrase is said when
coverage >= ``min_coverage``; then extras above ``extra_token_cap`` make it
:data:`~..strategy.AMBIGUOUS`, a repair (a word skipped inside the alignment, a word of the
target said before it — "the cat… the cat sat" — or a repair cue) makes it
:data:`~..strategy.SELF_CORRECTED`, and otherwise it is :data:`~..strategy.FLUENT`. Restarts
count as tries: more than ``max_attempts`` is :data:`~..strategy.AMBIGUOUS` too.

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

from dataclasses import dataclass

from omnia.plugins.reviewing.voice_answer.matching.strategies.strategy import (
    AMBIGUOUS,
    FAIL,
    FLUENT,
    REASON_NOT_SAID,
    REASON_SAID,
    REASON_TOO_LONG,
    REASON_TOO_MANY_ATTEMPTS,
    SELF_CORRECTED,
    MatchRequest,
    MatchResult,
    TargetMatcher,
)
from omnia.plugins.reviewing.voice_answer.matching.tokens import (
    SpanScorer,
    TokenScorer,
)

#: What a transcript word skipped inside the alignment costs (a pair earns up to 1.0).
INSERTION = 0.1
#: What a target word not said costs.
DELETION = 1.0
_NONE = float("-inf")
#: How an alignment cell was reached when no pair was made there.
_DELETED = "deleted"
_INSERTED = "inserted"


@dataclass(frozen=True)
class _Pair:
    """Target words ``[target, target_end)`` said as transcript words ``[heard, heard_end)``:
    one to one, or a run of either side written as one word."""

    target: int
    target_end: int
    heard: int
    heard_end: int
    score: float

    @property
    def words(self) -> int:
        """The target words it covers."""
        return self.target_end - self.target


@dataclass(frozen=True)
class _Alignment:
    """The best alignment: which transcript words each matched target word paired with."""

    pairs: tuple[_Pair, ...]

    @property
    def span(self) -> tuple[int, int]:
        return (self.pairs[0].heard, self.pairs[-1].heard_end)

    @property
    def covered(self) -> int:
        """Target words matched."""
        return sum(pair.words for pair in self.pairs)

    @property
    def earned(self) -> float:
        """Each matched target word's score, summed."""
        return sum(pair.score * pair.words for pair in self.pairs)

    def used(self) -> tuple[int, ...]:
        """The transcript words the pairs took, in order."""
        return tuple(
            i for pair in self.pairs for i in range(pair.heard, pair.heard_end)
        )

    def inserted(self) -> int:
        """Transcript words skipped between the first and the last pair."""
        start, end = self.span
        return (end - start) - len(self.used())


class PhraseAlignment(TargetMatcher):
    """The phrase strategy described in the module docstring."""

    def __init__(self, scorer: TokenScorer, strategy: str = "") -> None:
        self._scorer = scorer
        self._spans = SpanScorer(scorer)
        self._strategy = strategy

    def match(self, request: MatchRequest) -> MatchResult:
        """The verdict on a multi-word ``request.target``."""
        target, heard = request.target, request.transcript_tokens
        limits = request.settings
        accept = limits.word_match
        alignment = self._align(target, heard, accept)
        if alignment is None:
            return self._result(FAIL, REASON_NOT_SAID)
        coverage = alignment.covered / len(target)
        score = alignment.earned / len(target)
        if coverage < limits.min_coverage:
            return self._result(FAIL, REASON_NOT_SAID, score, coverage)
        restarts = self._restarts(target, heard, alignment.span[0], accept)
        attempts = 1 + restarts
        kept = alignment.used()
        extra = (len(heard) - len(kept)) / len(target)
        repaired = restarts or alignment.inserted() or request.repairs
        verdict, reason = (SELF_CORRECTED if repaired else FLUENT), REASON_SAID
        if attempts > limits.max_attempts:
            verdict, reason = AMBIGUOUS, REASON_TOO_MANY_ATTEMPTS
        elif extra > limits.extra_token_cap:
            verdict, reason = AMBIGUOUS, REASON_TOO_LONG
        return self._result(
            verdict, reason, score, coverage, attempts, alignment.span, kept
        )

    def _result(
        self,
        verdict: str,
        reason: str,
        score: float = 0.0,
        coverage: float = 0.0,
        attempts: int = 0,
        span: tuple[int, int] | None = None,
        kept: tuple[int, ...] = (),
    ) -> MatchResult:
        return MatchResult(
            verdict, score, coverage, attempts, span, reason, self._strategy, kept
        )

    def _restarts(
        self, target: tuple[str, ...], heard: tuple[str, ...], start: int, accept: float
    ) -> int:
        """False starts before the alignment: words there that open the target again.

        Each run of words before ``start`` that begins with the target's first word is one
        restart ("the cat… the cat sat": one).
        """
        restarts = 0
        for at in range(start):
            if self._scorer.score(target[0], heard[at]) >= accept:
                restarts += 1
        return restarts

    def _align(
        self, target: tuple[str, ...], heard: tuple[str, ...], accept: float
    ) -> _Alignment | None:
        """The best semi-global alignment, or None when no word pairs at all."""
        n, m = len(target), len(heard)
        if not n or not m:
            return None
        # best[i][j]: the best score aligning target[:i] ending at or before heard[j-1]; how
        # it got there in step[i][j] (a pair, or None for a word skipped). A row 0 of zeros
        # lets the alignment start anywhere in the transcript at no cost.
        best = [[0.0] * (m + 1)] + [[_NONE] * (m + 1) for _ in range(n)]
        step: list[list[_Pair | str | None]] = [[None] * (m + 1) for _ in range(n + 1)]
        for i in range(1, n + 1):
            best[i][0] = -DELETION * i
            step[i][0] = _DELETED
            for j in range(1, m + 1):
                best[i][j], step[i][j] = best[i - 1][j] - DELETION, _DELETED
                # Ties go to a skipped transcript word, then to a pair (the one to one first).
                if best[i][j - 1] - INSERTION >= best[i][j]:
                    best[i][j], step[i][j] = best[i][j - 1] - INSERTION, _INSERTED
                for words, said in self._spans.shapes:
                    if words > i or said > j:
                        continue
                    pair = self._spans.score(target[i - words : i], heard[j - said : j])
                    earned = best[i - words][j - said] + pair * words
                    paired = isinstance(step[i][j], _Pair)
                    if pair >= accept and (
                        earned > best[i][j] or (earned == best[i][j] and not paired)
                    ):
                        best[i][j] = earned
                        step[i][j] = _Pair(i - words, i, j - said, j, pair)
        end = max(range(m + 1), key=lambda j: best[n][j])
        pairs = self._trace(step, n, end)
        return _Alignment(tuple(reversed(pairs))) if pairs else None

    @staticmethod
    def _trace(step: list[list[_Pair | str | None]], i: int, j: int) -> list[_Pair]:
        """Walk back from ``step[i][j]``, collecting the pairs (last first)."""
        pairs: list[_Pair] = []
        while i > 0 and j > 0:
            move = step[i][j]
            if isinstance(move, _Pair):
                pairs.append(move)
                i, j = move.target, move.heard
            elif move == _INSERTED:
                j -= 1
            else:
                i -= 1
        return pairs
