"""Where a small reviewer widget floats: one of the card area's four corners.

Grading Status' label and Conversation View's button both sit in a corner of the reviewer's
card webview, ``position: fixed`` and appended to ``<body>`` outside Anki's ``#qa``, so the card
never moves and Anki's answer buttons (a separate webview) are never covered. They offer the
same four corners, store them as the same values and show them with the same words, so that
vocabulary lives here rather than in either plugin (``plugins/*`` may not import each other,
ADR-019).

Each widget's own stylesheet places its element in the chosen corner, with the same offsets
(``gui/grading_status/web/pill.css`` is the reference): the top corners start 44px down, below
Anki's flag and mark star; bottom right stays clear of Auto Flip's countdown ring.

Pure: only :mod:`omnia.core.i18n`.
"""

from __future__ import annotations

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
