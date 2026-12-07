"""Where a reviewer widget may be put: :class:`Placements`, its own home first, then the corners.

Every reviewer widget has a home of its own (ADR-038): Anki's bottom bar after Edit
(:data:`omnia.core.reviewer.bottom_bar.BAR_PLACEMENTS`) or the slot its card template keeps for
it (:data:`omnia.core.reviewer.placement.card_slot.SLOT_PLACEMENTS`). It still offers the four corners of
:mod:`omnia.core.reviewer.placement.corner` for a learner who prefers them. A widget's ``position`` setting
is that choice, stored as a plain string (ADR-010).

Pure: only :mod:`omnia.core.language.i18n` and the corner vocabulary.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from omnia.core.language.i18n import Text
from omnia.core.reviewer.placement.corner import CORNER_LABELS, CORNERS


@dataclass(frozen=True)
class Placements:
    """The places a widget's ``position`` setting offers: its home first, then the four corners.

    The home is the default, and what a value this build does not know reads as (ADR-024).

    Attributes:
        home: The stored value of the widget's own place, e.g. ``"bottom_bar"``.
        home_label: What that value reads as in a settings form.
    """

    home: str
    home_label: Text

    @property
    def values(self) -> tuple[str, ...]:
        """Every stored value, the home first: the ``choices`` of a ``position`` field."""
        return (self.home, *CORNERS)

    @property
    def labels(self) -> dict[str, Text]:
        """What each stored value reads as: the ``choice_labels`` of a ``position`` field."""
        return {self.home: self.home_label, **CORNER_LABELS}

    def normalize(self, value: Any) -> str:
        """``value`` when it names one of :attr:`values`, else the home.

        Translated, never rejected: the setting is synced (ADR-010, ADR-024).
        """
        return value if value in self.values else self.home
