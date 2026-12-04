"""Where a small reviewer widget floats: one of the card area's four corners.

Grading Status' label, Voice Answer's microphone and Conversation View's button may each sit in
a corner of the reviewer's card webview, ``position: fixed`` and appended to ``<body>`` outside
Anki's ``#qa``, so the card never moves and Anki's answer buttons (a separate webview) are never
covered. They offer the same four corners, store them as the same values, show them with the
same words and place their element with the same rules, so all of that lives here rather than
in any one plugin (``plugins/*`` may not import each other, ADR-019).

A corner is no widget's usual place any more: each has a home of its own (Anki's bottom bar,
or a slot its card template keeps for it, ADR-038) and keeps the corners for a learner who
prefers them. :class:`Placements` is that choice: the home first, then the corners.

:func:`corner_css` is the placement: a widget's stylesheet prepends it and keeps only its own
look. The corners, and what else lives in them:

* top right / top left — 44px down, below Anki's flag (``#_flag``, top right) and mark star
  (``#_mark``, top left), which sit in the first ~40px of the card area;
* bottom right — 72px from the right edge, clear of Auto Flip's countdown ring (48px wide, 16px
  from the corner);
* bottom left — free unless a learner moves a widget there.

Two widgets moved to the same corner overlap: the guides say to keep them apart.

A bottom corner stacks its children upwards, so a panel opens above its button.

Pure: only :mod:`omnia.core.i18n`.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from omnia.core.i18n import Text

#: The corners of the card area a widget may sit in, as stored in settings.
CORNERS: tuple[str, ...] = ("top_right", "top_left", "bottom_right", "bottom_left")

#: What each stored corner reads as in a settings form.
CORNER_LABELS: dict[str, Text] = {
    "top_right": Text("Top right", "Trên bên phải"),
    "top_left": Text("Top left", "Trên bên trái"),
    "bottom_right": Text("Bottom right", "Dưới bên phải"),
    "bottom_left": Text("Bottom left", "Dưới bên trái"),
}


def normalize_corner(value: Any, default: str) -> str:
    """``value`` when it names a corner, else ``default``.

    Translated, never rejected: the setting is synced, and a value written by a newer build (or
    by hand) must still put the widget somewhere (ADR-024).
    """
    return value if value in CORNERS else default


@dataclass(frozen=True)
class Placements:
    """Where a reviewer widget may be put: a home of its own first, then the four corners.

    A widget whose usual place is not a corner (the bottom bar after Edit, a slot its card
    template keeps for it) still offers the corners for a learner who prefers them. The home is
    the default, and what a value this build does not know reads as (ADR-024).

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


#: How each corner places a widget: its offsets from the card area's edges, and the direction its
#: children stack in (a panel below a top button, above a bottom one).
_PLACEMENT: dict[str, tuple[tuple[str, str], ...]] = {
    "top_right": (
        ("top", "44px"),
        ("right", "8px"),
        ("flex-direction", "column"),
        ("align-items", "flex-end"),
    ),
    "top_left": (
        ("top", "44px"),
        ("left", "8px"),
        ("flex-direction", "column"),
        ("align-items", "flex-start"),
    ),
    "bottom_right": (
        ("bottom", "8px"),
        ("right", "72px"),
        ("flex-direction", "column-reverse"),
        ("align-items", "flex-end"),
    ),
    "bottom_left": (
        ("bottom", "8px"),
        ("left", "8px"),
        ("flex-direction", "column-reverse"),
        ("align-items", "flex-start"),
    ),
}


def corner_css(selector: str, modifier: str) -> str:
    """The stylesheet rules that place ``selector`` in a corner of the card area.

    The element is fixed and a flex column; the corner is chosen by a class ``<modifier><corner>``
    on it, e.g. ``corner_css("#omnia-grading-status", "omnia-gs--")`` places
    ``#omnia-grading-status.omnia-gs--top_right``. The widget's own stylesheet comes after these
    rules and styles everything else.

    Args:
        selector: The widget's root element, e.g. ``"#omnia-thread-view"``.
        modifier: The class prefix its script puts before the corner, e.g. ``"omnia-tv--"``.
    """
    rules = [f"{selector} {{ position: fixed; display: flex; }}"]
    for corner in CORNERS:
        declarations = " ".join(
            f"{name}: {value};" for name, value in _PLACEMENT[corner]
        )
        rules.append(f"{selector}.{modifier}{corner} {{ {declarations} }}")
    return "\n".join(rules) + "\n"
