"""A place a card template keeps for an Omnia widget: :class:`CardSlot` (ADR-038).

A template opts in with one empty element where the widget should sit, e.g. at the end of its
top row::

    <span class="omnia-slot" data-omnia="thread_view"></span>

The widget's script prepends :data:`SLOT_JS` (``web/card_slot.js``), which mounts the widget
there when the card shows and keeps it there across Anki's redraws of ``#qa`` (and a template's
own rebuild of the row the slot is in). A card whose template has no slot gets the widget in a
corner instead (:data:`FALLBACK_CORNER`, through the corner rules of
:mod:`omnia.core.reviewer.placement.corner`). Inside a slot the widget is part of the
card's own layout; its stylesheet styles that case (a panel opens below a button there).

A widget's ``position`` setting offers :data:`SLOT_PLACEMENTS`: the slot (the default), then the
four corners, which the widget then keeps whatever the template holds.

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

from dataclasses import dataclass
from html import escape
from pathlib import Path
from typing import Any

from omnia.core.language.i18n import Text
from omnia.core.reviewer.placement.placements import Placements

#: A widget's ``position`` value for the card's slot.
CARD_SLOT = "card_slot"
#: The class of a slot element; its ``data-omnia`` names the plugin it is kept for.
SLOT_CLASS = "omnia-slot"
#: Where a slotted widget goes on a card whose template keeps no slot for it. Top LEFT: top right
#: is where Grading Status' label sat before the bottom bar, and a stored corner keeps it there.
FALLBACK_CORNER = "top_left"
#: The slot (the default) or a corner.
SLOT_PLACEMENTS = Placements(
    CARD_SLOT,
    Text("In the card (else top left)", "Trong thẻ (nếu không có thì trên bên trái)"),
)
#: Defines ``window.omniaSlot`` (``place(plugin, node, onPlace)``, ``release(plugin)``) once.
SLOT_JS = (Path(__file__).resolve().parent / "web" / "card_slot.js").read_text(
    encoding="utf-8"
)


@dataclass(frozen=True)
class CardSlot:
    """The slot a card template keeps for ``plugin_id``'s widget."""

    plugin_id: str

    @property
    def html(self) -> str:
        """What a template writes to keep the place."""
        return (
            f'<span class="{SLOT_CLASS}" data-omnia="{escape(self.plugin_id)}"></span>'
        )

    @staticmethod
    def placement(position: Any) -> dict[str, Any]:
        """Where a widget set to ``position`` goes, for its script, as JSON-ready values.

        ``{"slot": True, "corner": FALLBACK_CORNER}`` for the slot (the corner when the card has
        none), ``{"slot": False, "corner": <corner>}`` for a corner. An unknown value reads as
        the slot (ADR-024).
        """
        position = SLOT_PLACEMENTS.normalize(position)
        if position == CARD_SLOT:
            return {"slot": True, "corner": FALLBACK_CORNER}
        return {"slot": False, "corner": position}
