"""Reviewer widgets in Anki's bottom bar, after Edit, with their popovers above it (ADR-038).

* :class:`BottomBar` — the seam: one row of plugin buttons in a fixed order, routed clicks and
  hovers, popovers in the card webview (``ctx.bar``).
* :class:`BarButton` / :class:`ButtonLook` — what a plugin declares, and how its button looks.
* :data:`BOTTOM_BAR` / :data:`BAR_PLACEMENTS` — the ``position`` value for the bar, and the
  choice of the bar or a corner a bar widget's setting offers.
* :data:`POPOVER_CSS` — the rules a plugin's panel stylesheet starts with.

Modules:

- ``bar_button``: A plugin's button in Anki's bottom bar (:class:`BarButton`) and its look on a
  card (:class:`ButtonLook`).
- ``bar_event``: What the bottom bar's script tells the seam: :class:`BarEvent`, validated
  (pure).
- ``bar_page``: The statements the seam runs in Anki's BOTTOM webview: :class:`BarPage` (pure).
- ``bottom_bar``: Omnia's buttons in Anki's bottom bar, right after Edit: the :class:`BottomBar`
  seam (ADR-038).
- ``popover``: The bottom bar's popovers in the CARD webview: :class:`Popover` builds their
  statements (pure).
"""

from __future__ import annotations

from omnia.core.reviewer.bottom_bar.bar_button import BarButton, ButtonLook
from omnia.core.reviewer.bottom_bar.bottom_bar import (
    BAR_PLACEMENTS,
    BOTTOM_BAR,
    NAMESPACE,
    BottomBar,
)
from omnia.core.reviewer.bottom_bar.popover import POPOVER_CSS

__all__ = [
    "BAR_PLACEMENTS",
    "BOTTOM_BAR",
    "NAMESPACE",
    "POPOVER_CSS",
    "BarButton",
    "BottomBar",
    "ButtonLook",
]
