"""A one-word target, looked for try by try (pure).

:class:`WordScan` walks the cleaned transcript in order and scores every word against the
target (:class:`~...tokens.TokenScorer`: spelling and sound). Each content word is a TRY; words
that only frame an answer ("the answer is", "I think") are not. The first try that scores
the request's ``word_match`` (:data:`~...tokens.ACCEPT` by default) or more decides:

* it is the first try -> :data:`~..strategy.FLUENT`, unless a later try matches the target
  better (a repair: "handstan… handstand"), which is then the one kept;
* it comes after wrong tries ("X1, X2, X") -> :data:`~..strategy.SELF_CORRECTED`;
* it comes after more than ``max_attempts`` tries, or the transcript holds more than
  ``extra_token_cap`` extra tries per target word -> :data:`~..strategy.AMBIGUOUS` (spraying
  answers until one lands is not knowing it).

No try accepted -> :data:`~..strategy.FAIL`.

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

from omnia.plugins.reviewing.voice_answer.matching.coverage import STOPWORDS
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

#: Words that frame an answer rather than try one (with English stopwords).
FRAMING = STOPWORDS | frozenset(
    {"answer", "think", "guess", "maybe", "probably", "word", "là", "câu", "trả", "lời"}
)


class WordScan(TargetMatcher):
    """The one-word strategy described in the module docstring."""

    def __init__(self, scorer: TokenScorer, strategy: str = "") -> None:
        self._scorer = scorer
        self._strategy = strategy

    def match(self, request: MatchRequest) -> MatchResult:
        """The verdict on a one-token ``request.target``."""
        target = request.target[0] if request.target else ""
        limits = request.settings
        accept = limits.word_match
        tries = 0
        for at, token in enumerate(request.transcript_tokens):
            score = self._scorer.score(target, token)
            if score < accept and token in FRAMING:
                continue
            tries += 1
            if score < accept:
                continue
            extra = self._tries(request) - 1
            at, score, tries = self._best(request, at, score, tries)
            verdict, reason = FLUENT if tries == 1 else SELF_CORRECTED, REASON_SAID
            if tries > limits.max_attempts:
                verdict, reason = AMBIGUOUS, REASON_TOO_MANY_ATTEMPTS
            elif extra > limits.extra_token_cap:
                verdict, reason = AMBIGUOUS, REASON_TOO_LONG
            return MatchResult(
                verdict, score, 1.0, tries, (at, at + 1), reason, self._strategy, (at,)
            )
        return MatchResult(FAIL, 0.0, 0.0, tries, None, REASON_NOT_SAID, self._strategy)

    def _best(
        self, request: MatchRequest, at: int, score: float, tries: int
    ) -> tuple[int, float, int]:
        """The accepted try at ``at``, or a later one that matches the target better:
        ``(index, score, tries up to it)``."""
        target = request.target[0] if request.target else ""
        accept = request.settings.word_match
        best = (at, score, tries)
        for later, token in enumerate(request.transcript_tokens[at + 1 :], at + 1):
            if token in FRAMING and self._scorer.score(target, token) < accept:
                continue
            tries += 1
            better = self._scorer.score(target, token)
            if better > best[1]:
                best = (later, better, tries)
        return best

    def _tries(self, request: MatchRequest) -> int:
        """Every try in the transcript, the ones after the accepted word included."""
        target = request.target[0] if request.target else ""
        accept = request.settings.word_match
        return sum(
            1
            for token in request.transcript_tokens
            if token not in FRAMING or self._scorer.score(target, token) >= accept
        )
