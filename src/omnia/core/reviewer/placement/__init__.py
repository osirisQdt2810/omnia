"""Where a reviewer widget sits: a corner of the card, a card template's slot, or a bar.

- ``corner``: the four corners of the card and the CSS that pins a widget to one.
- ``placements``: :class:`Placements`, the set of places one widget may be put, with labels.
- ``card_slot``: :class:`CardSlot`, the slot a card template opens for Omnia's widgets, and
  its script (``web/card_slot.js``).

Anki's bottom bar is a seam of its own (``core/reviewer/bottom_bar``). Inside this package the
modules import one another by module path, never through this package.
"""

from omnia.core.reviewer.placement.card_slot import (
    CARD_SLOT,
    FALLBACK_CORNER,
    SLOT_JS,
    SLOT_PLACEMENTS,
    CardSlot,
)
from omnia.core.reviewer.placement.corner import (
    CORNER_LABELS,
    CORNERS,
    corner_css,
    normalize_corner,
)
from omnia.core.reviewer.placement.placements import Placements

__all__ = [
    "CARD_SLOT",
    "CORNERS",
    "CORNER_LABELS",
    "FALLBACK_CORNER",
    "SLOT_JS",
    "SLOT_PLACEMENTS",
    "CardSlot",
    "Placements",
    "corner_css",
    "normalize_corner",
]
