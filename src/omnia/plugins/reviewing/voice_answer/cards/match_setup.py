"""How a card's spoken answer is matched and what a repair costs (pure).

:class:`MatchSetup` is one card's answer-matching setup: the strategy, its tolerance
(:class:`~omnia.plugins.reviewing.voice_answer.matching.strategies.contract.MatchLimits`: tries,
sentence match, extra words, word match), and what a self-corrected answer pays (the
self-correction penalty, once or per extra try). Voice Answer's global
settings are the defaults; a card's setup overrides them all at once under Advanced in Fields
per note type, with "Override answer matching" ticked (``match_override``). A value this build
does not know (a newer build's strategy, a number out of range) reads as the global one.

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any

from omnia.plugins.reviewing.voice_answer.cards.match_fields import WORD_MATCH_RANGE
from omnia.plugins.reviewing.voice_answer.matching.grading import (
    SELF_CORRECTION_PENALTY,
)
from omnia.plugins.reviewing.voice_answer.matching.strategies import (
    DEFAULT_STRATEGY,
    STRATEGIES,
    MatchLimits,
)


@dataclass(frozen=True)
class MatchSetup:
    """One card's answer matching.

    Attributes:
        strategy: The matching strategy's id.
        limits: Its tolerance (tries, phrase coverage, extra words, word match).
        penalty: What a self-corrected answer's score pays (0..1).
        per_try: Whether it is paid once per wrong try.
    """

    strategy: str = DEFAULT_STRATEGY
    limits: MatchLimits = field(default_factory=MatchLimits)
    penalty: float = SELF_CORRECTION_PENALTY
    per_try: bool = False

    @classmethod
    def of(cls, settings: Any, setup: Mapping[str, Any]) -> MatchSetup:
        """The setup of a card: its own values when it overrides, else the global ones."""
        own: Mapping[str, Any] = setup if setup.get("match_override") is True else {}
        strategy = _pick(own, settings, "match_strategy", lambda v: v in STRATEGIES)
        attempts = _pick(own, settings, "max_attempts", lambda v: _int(v) and v >= 1)
        coverage = _pick(own, settings, "match_coverage", lambda v: _num(v, 0.0, 1.0))
        low, high = WORD_MATCH_RANGE
        word = _pick(own, settings, "word_match", lambda v: _num(v, low - 1e-9, high))
        penalty = _pick(
            own, settings, "self_correction_penalty", lambda v: _num(v, -1e-9, 1.0)
        )
        per_try = _pick(own, settings, "penalty_per_try", lambda v: isinstance(v, bool))
        return cls(
            strategy if strategy in STRATEGIES else DEFAULT_STRATEGY,
            MatchLimits(
                int(attempts),
                float(coverage),
                float(settings.extra_token_cap),
                float(word),
            ),
            max(0.0, min(1.0, float(penalty))),
            per_try is True,
        )


def _pick(own: Mapping[str, Any], settings: Any, key: str, valid: Any) -> Any:
    """The card's own ``key`` when it is a valid value, else the global one."""
    value = own.get(key)
    return value if value is not None and valid(value) else getattr(settings, key)


def _int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value >= 0


def _num(value: Any, low: float, high: float) -> bool:
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and low < value <= high
    )
