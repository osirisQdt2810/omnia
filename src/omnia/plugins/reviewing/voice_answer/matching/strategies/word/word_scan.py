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

A target written as one word may be heard as several, and the other way round ("lobster pot"
for "lobsterpot", :class:`~...tokens.SpanScorer`): a run of up to three transcript words
written together is one try, scored like a single word, whenever that beats its first word
alone.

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
from omnia.plugins.reviewing.voice_answer.matching.tokens import (
    SpanScorer,
    TokenScorer,
)

#: Words that frame an answer rather than try one (with English stopwords).
FRAMING = STOPWORDS | frozenset(
    {"answer", "think", "guess", "maybe", "probably", "word", "là", "câu", "trả", "lời"}
)


class WordScan(TargetMatcher):
    """The one-word strategy described in the module docstring."""

    def __init__(self, scorer: TokenScorer, strategy: str = "") -> None:
        self._scorer = scorer
        self._spans = SpanScorer(scorer)
        self._strategy = strategy

    def match(self, request: MatchRequest) -> MatchResult:
        """The verdict on a one-token ``request.target``."""
        target = request.target[0] if request.target else ""
        tokens = request.transcript_tokens
        limits = request.settings
        accept = limits.word_match
        tries = 0
        for at, token in enumerate(tokens):
            score, width = self._try_at(target, tokens, at)
            if score < accept and token in FRAMING:
                continue
            tries += 1
            if score < accept:
                continue
            extra = self._tries(request) - 1
            at, width, score, tries = self._best(request, at, width, score, tries)
            verdict, reason = FLUENT if tries == 1 else SELF_CORRECTED, REASON_SAID
            if tries > limits.max_attempts:
                verdict, reason = AMBIGUOUS, REASON_TOO_MANY_ATTEMPTS
            elif extra > limits.extra_token_cap:
                verdict, reason = AMBIGUOUS, REASON_TOO_LONG
            span = (at, at + width)
            kept = tuple(range(*span))
            return MatchResult(
                verdict, score, 1.0, tries, span, reason, self._strategy, kept
            )
        return MatchResult(FAIL, 0.0, 0.0, tries, None, REASON_NOT_SAID, self._strategy)

    def _try_at(
        self, target: str, tokens: tuple[str, ...], at: int
    ) -> tuple[float, int]:
        """The try that starts at ``at``: ``(score, words)``, the word alone unless a run of
        words written together from it scores higher."""
        best = (self._scorer.score(target, tokens[at]), 1)
        for words, said in self._spans.shapes:
            if words != 1 or said == 1 or at + said > len(tokens):
                continue
            score = self._spans.score((target,), tokens[at : at + said])
            if score > best[0]:
                best = (score, said)
        return best

    def _best(
        self, request: MatchRequest, at: int, width: int, score: float, tries: int
    ) -> tuple[int, int, float, int]:
        """The accepted try at ``at``, or a later one that matches the target better:
        ``(index, words, score, tries up to it)``."""
        target = request.target[0] if request.target else ""
        tokens = request.transcript_tokens
        accept = request.settings.word_match
        best = (at, width, score, tries)
        later = at + width
        while later < len(tokens):
            better, words = self._try_at(target, tokens, later)
            if tokens[later] in FRAMING and better < accept:
                later += 1
                continue
            tries += 1
            if better > best[2]:
                best = (later, words, better, tries)
            later += words if better >= accept else 1
        return best

    def _tries(self, request: MatchRequest) -> int:
        """Every try in the transcript, the ones after the accepted word included (a run of
        words written together that matches the target is one)."""
        target = request.target[0] if request.target else ""
        tokens = request.transcript_tokens
        accept = request.settings.word_match
        tries = 0
        at = 0
        while at < len(tokens):
            score, words = self._try_at(target, tokens, at)
            if score >= accept:
                tries += 1
                at += words
                continue
            tries += tokens[at] not in FRAMING
            at += 1
        return tries
