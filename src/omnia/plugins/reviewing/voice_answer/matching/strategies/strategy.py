"""What every matching strategy takes and gives back, and the interface it implements (pure).

A strategy answers one question: was the target said in this (already cleaned) transcript,
and how? It receives a :class:`MatchRequest` and returns a :class:`MatchResult` whose
``verdict`` is one of:

* :data:`FLUENT` — said, at the first try;
* :data:`SELF_CORRECTED` — said, after wrong tries, a false start or a repair cue;
* :data:`FAIL` — not said (grading then does what it always did);
* :data:`AMBIGUOUS` — said, but among guesses: a competing answer said as well, more tries
  than allowed, or a transcript too long for its target. Not counted as correct.

A result also says which transcript words ANSWERED (``kept``): for each word of the target,
the attempt that matched it best, in the target's order. "headstand handstand" for "handstand"
keeps "handstand"; "the cat sa the cat sat" for "the cat sat" keeps the second "the cat sat".
The checker turns them into the cleaned answer (``said``) that is typed and shown, the whole
transcript staying readable beside it.

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any, ClassVar, Optional

from omnia.core.language.i18n import Text, t
from omnia.plugins.reviewing.voice_answer.matching.tokens import (
    ACCEPT,
    FuzzyPhoneticScorer,
    TokenScorer,
)

WORD = "word"
PHRASE = "phrase"
KINDS = (WORD, PHRASE)

FLUENT = "fluent"
SELF_CORRECTED = "self_corrected"
FAIL = "fail"
AMBIGUOUS = "ambiguous"
VERDICTS = (FLUENT, SELF_CORRECTED, FAIL, AMBIGUOUS)

#: Why a result is what it is (``MatchResult.reason``).
REASON_SAID = "said"
REASON_NOT_SAID = "not_said"
REASON_COMPETITOR = "competitor"
REASON_TOO_MANY_ATTEMPTS = "too_many_attempts"
REASON_TOO_LONG = "too_long"


@dataclass(frozen=True)
class MatchLimits:
    """How much hesitation a strategy tolerates (Voice Answer's settings).

    Attributes:
        max_attempts: The most tries before the target that still count (the target's own
            included): ``3`` accepts "X1, X2, X".
        min_coverage: The share of a phrase's words that must be said, 0..1.
        extra_token_cap: The most extra words per target word: ``3.0`` lets a one-word target
            sit in a transcript of four words.
        word_match: The score at which a heard word counts as a target word ("Word match").
    """

    max_attempts: int = 3
    min_coverage: float = 0.9
    extra_token_cap: float = 3.0
    word_match: float = ACCEPT


@dataclass(frozen=True)
class MatchRequest:
    """One target, and the transcript it is looked for in.

    Attributes:
        target: The target's tokens, cleaned like the transcript.
        kind: :data:`WORD` (one token) or :data:`PHRASE`.
        transcript_tokens: What was said, cleaned (:mod:`..tokens.cleaner`).
        competitors: Other answers the card offers, each as tokens; one of them said as well
            makes the answer :data:`AMBIGUOUS`.
        settings: The tolerance.
        cues: Where the cleaner took a repair cue out of the transcript: the index of the
            token after each (:attr:`~..tokens.CleanedTranscript.cues`).
    """

    target: tuple[str, ...]
    kind: str
    transcript_tokens: tuple[str, ...]
    competitors: tuple[tuple[str, ...], ...] = ()
    settings: MatchLimits = MatchLimits()
    cues: tuple[int, ...] = ()


@dataclass(frozen=True)
class MatchResult:
    """A strategy's verdict on one :class:`MatchRequest`.

    Attributes:
        verdict: One of :data:`VERDICTS`.
        score: How alike the matched words were, 0..1 (1.0: said exactly).
        coverage: The share of the target's words matched, 0..1.
        attempts: The tries up to and including the accepted one (0 when nothing was tried).
        matched_span: ``(start, end)`` of the transcript tokens the target matched, or None.
        reason: One of the ``REASON_*`` values.
        strategy: The id of the strategy that decided.
        kept: The transcript indexes of the best attempt of each target word, in the target's
            order (empty when nothing was matched, or the strategy does not say).
        said: The cleaned answer, those words joined, set by the checker when an accepted
            answer came with repairs or other words around it ("headstand handstand" ->
            "handstand"); ``""`` otherwise.
    """

    verdict: str
    score: float = 0.0
    coverage: float = 0.0
    attempts: int = 0
    matched_span: Optional[tuple[int, int]] = None
    reason: str = REASON_NOT_SAID
    strategy: str = ""
    kept: tuple[int, ...] = ()
    said: str = ""

    @property
    def accepted(self) -> bool:
        """Whether the target counts as said (fluently or after correcting itself)."""
        return self.verdict in (FLUENT, SELF_CORRECTED)

    @property
    def repairs(self) -> int:
        """How many times the answer was repaired: tries before the accepted one, at least one
        for a self-corrected answer (a restart or a word put in again inside a phrase).
        """
        if self.verdict != SELF_CORRECTED:
            return 0
        return max(self.attempts - 1, 1)

    def note(self) -> str:
        """One short line for the panel and Grading Status (``""`` when there is nothing to
        say: a fluent answer, or one not said)."""
        if self.verdict == SELF_CORRECTED and self.attempts > 1:
            return t(
                "Self-corrected ({attempts} tries)",
                "Tự sửa ({attempts} lần thử)",
                attempts=self.attempts,
            )
        if self.verdict == SELF_CORRECTED:
            return t("Self-corrected", "Tự sửa")
        if self.reason == REASON_COMPETITOR:
            return t(
                "Another answer was said too: counted as a guess",
                "Có nói kèm một đáp án khác: bị tính là đoán",
            )
        if self.verdict == AMBIGUOUS:
            return t(
                "Too many tries or words: counted as a guess",
                "Quá nhiều lần thử hoặc quá nhiều từ: bị tính là đoán",
            )
        return ""

    def payload(self) -> dict[str, Any]:
        """The JSON-ready shape a template reads (the coverage payload's ``attempt``)."""
        return {
            "verdict": self.verdict,
            "score": round(self.score, 3),
            "coverage": round(self.coverage, 3),
            "attempts": self.attempts,
            "reason": self.reason,
            "strategy": self.strategy,
            "note": self.note(),
            "said": self.said,
        }


class MatchStrategy(ABC):
    """A way of deciding whether a target was said: one subclass per algorithm.

    To add one: subclass it in a module of :mod:`..strategies`, give it a unique ``id`` and
    EN/VI ``label`` and ``help``, decorate it with ``@register_strategy``, and import the module
    in the package's ``__init__``. The settings offer it at once, and the contract tests
    (``tests/.../strategies/test_strategy.py``) run it.

    Args:
        scorer: How alike two words are, shared by every strategy that compares words
            (default: spelling plus English sound).
    """

    #: The stored setting value (``match_strategy``); never renamed once shipped (ADR-010).
    id: ClassVar[str]
    label: ClassVar[Text]
    help: ClassVar[Text]

    def __init__(self, scorer: Optional[TokenScorer] = None) -> None:
        self.scorer = scorer or FuzzyPhoneticScorer()

    @abstractmethod
    def match(self, request: MatchRequest) -> MatchResult:
        """The verdict on ``request``."""


class TargetMatcher(ABC):
    """One kind of target (a word, a phrase), looked for by a composite strategy."""

    @abstractmethod
    def match(self, request: MatchRequest) -> MatchResult:
        """The verdict on ``request``, whose ``kind`` this matcher handles."""
