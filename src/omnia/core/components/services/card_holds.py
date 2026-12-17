"""Which Omnia component holds a card suspended: the marks every locking component honours.

Pure: no ``aqt``/``anki`` import.

Two components lock cards by suspending them: Memory Stages (a note's next card waits for the
one before it) and Study Path (a whole note waits for its topics). Each tells ITS suspension
from the learner's by a mark in the card's custom data (ADR-026), and each unsuspends only cards
it marked. With two of them, that rule is no longer enough: a card both hold must stay suspended
until BOTH let go, or one of them unsuspends a card the other still means to keep locked.

So each locking component declares its mark here while it runs (:meth:`CardHolds.declare`): the
custom-data key and the value that means "held". Before it unsuspends a card it asks
:meth:`CardHolds.held_by_others`; a card someone else holds keeps its suspension, and only the
mark goes. Published through :mod:`omnia.core.components.services` under ``card_holds.<owner>``
(ADR-019, ADR-089), so neither component imports the other and core names neither.

A card suspended with no declared mark is the learner's: nothing here ever claims it.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from typing import Any, ClassVar

from omnia.core.components.services.registry import provide, provided, revoke


@dataclass(frozen=True)
class HoldMark:
    """One owner's mark: ``custom_data[key] == value`` means the owner holds the card.

    Attributes:
        owner: The component's id (``word_mastery``, ``study_path``).
        key: The custom-data key it writes (at most 8 bytes, ADR-026).
        value: The value of that key that means "held" (its other values do not hold).
    """

    owner: str
    key: str
    value: str

    def holds(self, custom_data: Mapping[str, Any]) -> bool:
        """Whether a card with ``custom_data`` carries this hold."""
        return custom_data.get(self.key) == self.value


class CardHolds:
    """Every hold mark declared at one moment: which owners hold a card suspended."""

    #: The service-name prefix the marks are published under.
    PREFIX: ClassVar[str] = "card_holds."

    def __init__(self, marks: Iterable[HoldMark]) -> None:
        self._marks = tuple(marks)

    @classmethod
    def declare(cls, mark: HoldMark) -> None:
        """Publish ``mark`` while its owner runs (replacing an earlier one of that owner)."""
        provide(cls.PREFIX + mark.owner, mark)

    @classmethod
    def withdraw(cls, owner: str) -> None:
        """Take ``owner``'s mark back; harmless when none was declared."""
        revoke(cls.PREFIX + owner)

    @classmethod
    def now(cls) -> CardHolds:
        """The marks declared right now (a snapshot: read it again before writing)."""
        return cls(
            mark for mark in provided(cls.PREFIX).values() if isinstance(mark, HoldMark)
        )

    @property
    def marks(self) -> tuple[HoldMark, ...]:
        """The marks, in the order they were declared."""
        return self._marks

    @property
    def keys(self) -> frozenset[str]:
        """Every custom-data key a mark is written under (for ``has-cd:`` searches)."""
        return frozenset(mark.key for mark in self._marks)

    def holders(self, custom_data: Mapping[str, Any]) -> frozenset[str]:
        """The owners holding a card with ``custom_data``."""
        return frozenset(mark.owner for mark in self._marks if mark.holds(custom_data))

    def held_by_others(self, custom_data: Mapping[str, Any], owner: str) -> bool:
        """Whether an owner other than ``owner`` holds a card with ``custom_data``."""
        return any(
            mark.owner != owner and mark.holds(custom_data) for mark in self._marks
        )
