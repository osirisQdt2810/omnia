"""Pluggable answer-matching strategies: was the target said, and how? (pure)

One abstract interface, :class:`MatchStrategy` (``match(MatchRequest) -> MatchResult``), and
one subpackage per algorithm, each registered by id in :data:`STRATEGIES`. Voice Answer's
``match_strategy`` setting picks one (default :data:`DEFAULT_STRATEGY`);
``AnswerChecker.attempt`` (:mod:`..checker`) builds the request from a card and runs it.
Strategies share the token tools of :mod:`..tokens` (the transcript cleaner and the
spelling-plus-sound scorer).

**Adding a strategy** — one subpackage here (its ``__init__`` exports the class, its modules
sit inside), no edits elsewhere but the import below:

1. subclass :class:`MatchStrategy`, with a unique ``id`` (stored in settings: never rename it),
   an EN/VI ``label`` and ``help`` (``Text``);
2. decorate it with ``@register_strategy``;
3. import its package in this ``__init__`` so the decorator runs.

The settings offer it at once, and the contract tests (every registered strategy, the same
fixtures) run it.

Modules:

- ``contract``: What every strategy takes and gives back, and the interface it implements.
- ``exact``: The strategy that tolerates nothing: today's behaviour, kept selectable.
- ``phrase``: A phrase or sentence target, aligned over what was said.
- ``registry``: The matching strategies Voice Answer can be set to, by id.
- ``tolerant``: The default strategy: hesitation-tolerant, with an anti-guessing check.
- ``word``: A one-word target, looked for try by try.

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

from omnia.plugins.reviewing.voice_answer.matching.strategies.contract import (
    AMBIGUOUS,
    FAIL,
    FLUENT,
    PHRASE,
    SELF_CORRECTED,
    VERDICTS,
    WORD,
    MatchLimits,
    MatchRequest,
    MatchResult,
    MatchStrategy,
    TargetMatcher,
)

# Imported for their ``@register_strategy`` (the order is the settings' order).
from omnia.plugins.reviewing.voice_answer.matching.strategies.exact import ExactMatch
from omnia.plugins.reviewing.voice_answer.matching.strategies.registry import (
    DEFAULT_STRATEGY,
    STRATEGIES,
    StrategyRegistry,
    register_strategy,
)
from omnia.plugins.reviewing.voice_answer.matching.strategies.tolerant import (
    TolerantMatch,
)

__all__ = [
    "AMBIGUOUS",
    "DEFAULT_STRATEGY",
    "FAIL",
    "FLUENT",
    "PHRASE",
    "SELF_CORRECTED",
    "STRATEGIES",
    "VERDICTS",
    "WORD",
    "ExactMatch",
    "MatchLimits",
    "MatchRequest",
    "MatchResult",
    "MatchStrategy",
    "StrategyRegistry",
    "TargetMatcher",
    "TolerantMatch",
    "register_strategy",
]
