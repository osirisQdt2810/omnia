"""A phrase or sentence target, aligned over what was said (pure).

:class:`PhraseAlignment` runs a semi-global alignment (Smith–Waterman-style local on the
transcript, global on the target) of the target's words over the transcript's:

* order is kept: the target's words must appear in the transcript in their order;
* a transcript word left out of the alignment inside it (a false start, a repeat) costs
  little (:data:`INSERTION`); words before and after it cost nothing;
* a target word not said costs :data:`DELETION`;
* two words pair when they score the request's ``word_match`` (:data:`~...tokens.ACCEPT` by
  default) or more (spelling and sound), and
  the pair earns its score.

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
from omnia.plugins.reviewing.voice_answer.matching.tokens import TokenScorer

#: What a transcript word skipped inside the alignment costs (a pair earns up to 1.0).
INSERTION = 0.1
#: What a target word not said costs.
DELETION = 1.0
_NONE = float("-inf")


@dataclass(frozen=True)
class _Alignment:
    """The best alignment: which transcript word each matched target word paired with."""

    pairs: tuple[tuple[int, int, float], ...]  # (target index, transcript index, score)

    @property
    def span(self) -> tuple[int, int]:
        return (self.pairs[0][1], self.pairs[-1][1] + 1)

    def inserted(self) -> int:
        """Transcript words skipped between the first and the last pair."""
        start, end = self.span
        return (end - start) - len(self.pairs)


class PhraseAlignment(TargetMatcher):
    """The phrase strategy described in the module docstring."""

    def __init__(self, scorer: TokenScorer, strategy: str = "") -> None:
        self._scorer = scorer
        self._strategy = strategy

    def match(self, request: MatchRequest) -> MatchResult:
        """The verdict on a multi-word ``request.target``."""
        target, heard = request.target, request.transcript_tokens
        limits = request.settings
        accept = limits.word_match
        alignment = self._align(target, heard, accept)
        if alignment is None:
            return self._result(FAIL, REASON_NOT_SAID)
        coverage = len(alignment.pairs) / len(target)
        score = sum(pair[2] for pair in alignment.pairs) / len(target)
        if coverage < limits.min_coverage:
            return self._result(FAIL, REASON_NOT_SAID, score, coverage)
        restarts = self._restarts(target, heard, alignment.span[0], accept)
        attempts = 1 + restarts
        extra = (len(heard) - len(alignment.pairs)) / len(target)
        repaired = restarts or alignment.inserted() or request.repairs
        verdict, reason = (SELF_CORRECTED if repaired else FLUENT), REASON_SAID
        if attempts > limits.max_attempts:
            verdict, reason = AMBIGUOUS, REASON_TOO_MANY_ATTEMPTS
        elif extra > limits.extra_token_cap:
            verdict, reason = AMBIGUOUS, REASON_TOO_LONG
        kept = tuple(pair[1] for pair in alignment.pairs)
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
        sim = [[self._scorer.score(t, h) for h in heard] for t in target]
        # best[i][j]: the best score aligning target[:i] ending at or before heard[j-1]. A row
        # 0 of zeros lets the alignment start anywhere in the transcript at no cost.
        best = [[0.0] * (m + 1)] + [[_NONE] * (m + 1) for _ in range(n)]
        for i in range(1, n + 1):
            best[i][0] = -DELETION * i
            for j in range(1, m + 1):
                options = [best[i - 1][j] - DELETION, best[i][j - 1] - INSERTION]
                if sim[i - 1][j - 1] >= accept:
                    options.append(best[i - 1][j - 1] + sim[i - 1][j - 1])
                best[i][j] = max(options)
        end = max(range(m + 1), key=lambda j: best[n][j])
        pairs = self._trace(best, sim, n, end, accept)
        return _Alignment(tuple(reversed(pairs))) if pairs else None

    @staticmethod
    def _trace(
        best: list[list[float]],
        sim: list[list[float]],
        i: int,
        j: int,
        accept: float,
    ) -> list[tuple[int, int, float]]:
        """Walk back from ``best[i][j]``, collecting the pairs (last first)."""
        pairs: list[tuple[int, int, float]] = []
        while i > 0 and j > 0:
            here = best[i][j]
            pair = sim[i - 1][j - 1]
            if pair >= accept and here == best[i - 1][j - 1] + pair:
                pairs.append((i - 1, j - 1, pair))
                i, j = i - 1, j - 1
            elif here == best[i][j - 1] - INSERTION:
                j -= 1
            else:
                i -= 1
        return pairs
