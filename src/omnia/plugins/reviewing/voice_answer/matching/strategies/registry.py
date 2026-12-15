"""The matching strategies Voice Answer can be set to, by id (pure).

Each strategy registers itself with ``@register_strategy``; the settings offer every id here,
and :meth:`StrategyRegistry.create` builds the chosen one. An id this build does not know (a
newer build's, synced) falls back to :data:`DEFAULT_STRATEGY`, never refusing the section.

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

from collections.abc import Iterator, Mapping
from typing import Optional

from omnia.core.language.i18n import Text
from omnia.plugins.reviewing.voice_answer.matching.strategies.contract import (
    MatchStrategy,
)
from omnia.plugins.reviewing.voice_answer.matching.tokens import TokenScorer

#: What Voice Answer matches with unless set otherwise: the hesitation-tolerant strategy.
DEFAULT_STRATEGY = "tolerant"


class StrategyRegistry(Mapping[str, type[MatchStrategy]]):
    """Id -> strategy class, in registration order."""

    def __init__(self) -> None:
        self._classes: dict[str, type[MatchStrategy]] = {}

    def __getitem__(self, strategy_id: str) -> type[MatchStrategy]:
        return self._classes[strategy_id]

    def __iter__(self) -> Iterator[str]:
        return iter(self._classes)

    def __len__(self) -> int:
        return len(self._classes)

    def register(self, cls: type[MatchStrategy]) -> type[MatchStrategy]:
        """Class decorator: record ``cls`` under its ``id``.

        Raises:
            ValueError: No ``id``, or an id already taken by another class.
        """
        strategy_id = getattr(cls, "id", "")
        if not strategy_id:
            raise ValueError(f"{cls.__name__} declares no strategy id")
        existing = self._classes.get(strategy_id)
        if existing is not None and existing is not cls:
            raise ValueError(
                f"strategy id {strategy_id!r} already registered to {existing.__name__}"
            )
        self._classes[strategy_id] = cls
        return cls

    def create(
        self, strategy_id: str, scorer: Optional[TokenScorer] = None
    ) -> MatchStrategy:
        """The strategy stored as ``strategy_id`` (else the default one), on ``scorer``."""
        cls = self._classes.get(strategy_id) or self._classes[DEFAULT_STRATEGY]
        return cls(scorer)

    def labels(self) -> dict[str, Text]:
        """``{id: label}``, for the settings' choice."""
        return {sid: cls.label for sid, cls in self._classes.items()}

    def help(self) -> dict[str, Text]:
        """``{id: one line of help}``, for the settings' choice."""
        return {sid: cls.help for sid, cls in self._classes.items()}


STRATEGIES = StrategyRegistry()
register_strategy = STRATEGIES.register
