"""One note type's entry of a per-card map: its setups by card template (ADR-095).

A ``note_type_map`` declared ``by_card`` keeps each note type's entry per card template: the
entry holds a :data:`CARDS_KEY` table of ``{card template name: setup}``, where the one key
:data:`ALL_CARDS` is a setup that serves every card of the note type. A card whose template has
no setup there, and no All cards setup either, is not ticked: the feature does not act on it.

An entry written before entries had cards (its setup keys at the top, no ``cards`` table) reads
as one All cards setup, one way: nothing is rewritten on load, and once a ``cards`` table is
stored the top-level keys are no longer read (an older build still reads them, ADR-010).

Read leniently: a setup that is not a table is no setup, and a ``cards`` value that is not a
table ticks no card.

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any, Optional

#: The key of an entry's per-card setups.
CARDS_KEY = "cards"
#: The setup that serves every card of the note type ("All cards").
ALL_CARDS = "*"


@dataclass(frozen=True)
class CardSetups:
    """The setups one note type's entry holds, by card template (:data:`ALL_CARDS` for all).

    Attributes:
        setups: ``{card template name or ALL_CARDS: setup}``, in stored order.
        legacy: Whether they were read from an entry without a ``cards`` table.
    """

    setups: Mapping[str, Mapping[str, Any]] = field(default_factory=dict)
    legacy: bool = False

    @classmethod
    def of(cls, entry: Any) -> CardSetups:
        """The setups of one stored entry (an entry that is not a table holds none)."""
        if not isinstance(entry, Mapping):
            return cls()
        if CARDS_KEY not in entry:
            top = {key: value for key, value in entry.items() if key != CARDS_KEY}
            return cls({ALL_CARDS: top}, legacy=True)
        cards = entry[CARDS_KEY]
        if not isinstance(cards, Mapping):
            return cls()
        return cls(
            {
                str(name): setup
                for name, setup in cards.items()
                if isinstance(setup, Mapping)
            }
        )

    @property
    def all_cards(self) -> bool:
        """Whether one setup serves every card."""
        return ALL_CARDS in self.setups

    def for_template(self, template: str) -> Optional[Mapping[str, Any]]:
        """The setup of a card of ``template``: its own, else All cards; None: not ticked."""
        own = self.setups.get(template) if template else None
        return own if own is not None else self.setups.get(ALL_CARDS)

    def values(self) -> list[Mapping[str, Any]]:
        """Every setup, in stored order."""
        return list(self.setups.values())
