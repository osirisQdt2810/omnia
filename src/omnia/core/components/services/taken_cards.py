"""Card templates a component asks itself, taken from another feature's own settings.

Pure: no ``aqt``/``anki`` import.

Two features must not both answer one card by voice: while AnkiVocabulary answers its wordweb
card by voice (a sample feature), Voice Answer's own settings for that card would describe a
listen that never happens. The component that asks the card declares it here while it runs
(:meth:`TakenCards.declare`): the note type and card template it takes, from which feature, and
why. The settings window asks :meth:`TakenCards.reason_for` before it opens that feature's
settings for the card, and says the reason instead (ADR-124). Published through
:mod:`omnia.core.components.services` under ``taken_cards.<owner>`` (ADR-019, ADR-089), so the
window imports neither component, and core names neither.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from typing import ClassVar, Optional

from omnia.core.components.services.registry import provide, provided, revoke


@dataclass(frozen=True)
class TakenCard:
    """One card template a component takes from a feature's own settings.

    Attributes:
        owner: The component's id (``wordweb_voice``).
        feature: The feature whose settings for the card are refused (``voice_answer``).
        note_type: The note type's name.
        card: The card template's name.
        reason: What the learner is told (a ``Text`` pair, or plain words).
    """

    owner: str
    feature: str
    note_type: str
    card: str
    reason: str


class TakenCards:
    """Every card taken at one moment."""

    #: The service-name prefix the declarations are published under.
    PREFIX: ClassVar[str] = "taken_cards."

    def __init__(self, taken: Iterable[TakenCard]) -> None:
        self._taken = tuple(taken)

    @classmethod
    def declare(cls, owner: str, taken: Iterable[TakenCard]) -> None:
        """Publish ``owner``'s cards while it runs (replacing what it declared before)."""
        provide(cls.PREFIX + owner, tuple(taken))

    @classmethod
    def withdraw(cls, owner: str) -> None:
        """Take ``owner``'s declaration back; harmless when it made none."""
        revoke(cls.PREFIX + owner)

    @classmethod
    def now(cls) -> TakenCards:
        """The cards taken right now (a snapshot)."""
        return cls(
            card
            for declared in provided(cls.PREFIX).values()
            if isinstance(declared, tuple)
            for card in declared
            if isinstance(card, TakenCard)
        )

    def reason_for(self, feature: str, note_type: str, card: str) -> Optional[str]:
        """Why ``feature`` may not have settings of its own for ``card`` of ``note_type``, or
        None when nothing takes it."""
        return next(
            (
                taken.reason
                for taken in self._taken
                if (taken.feature, taken.note_type, taken.card)
                == (feature, note_type, card)
            ),
            None,
        )
