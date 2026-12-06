"""What the bottom bar's script tells the seam: :class:`BarEvent`, validated (pure).

The bar sends the compact ``pycmd`` form under the seam's own namespace::

    omnia:bottom_bar:hover:<plugin id>:<at>   the pointer went over a button at ``at``
    omnia:bottom_bar:leave:<plugin id>        ... and left it
    omnia:bottom_bar:pin:<plugin id>:<at>     a button with a panel was clicked
    omnia:bottom_bar:close                    Esc in the bar: close every popover

``at`` is the button's left edge as a fraction of the bar's width (0 to 1). Both webviews span
the window's width, but only the card webview zooms (View → Zoom In), so a pixel count from
the bar would land in the wrong place there; the same fraction of the card webview's width
lands right above the button.
"""

from __future__ import annotations

import math
import re
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any, Optional

HOVER = "hover"
LEAVE = "leave"
PIN = "pin"
CLOSE = "close"
#: Every op the bar sends, and whether it names a button.
OPS: dict[str, bool] = {HOVER: True, LEAVE: True, PIN: True, CLOSE: False}

# A button's id: its plugin's id, or ``<plugin id>.<name>`` for a further button.
_PLUGIN = re.compile(r"[a-z][a-z0-9_]*(?:\.[a-z][a-z0-9_]*)?\Z")


@dataclass(frozen=True)
class BarEvent:
    """One message from the bar.

    Attributes:
        op: One of :data:`OPS`.
        plugin: The button's id (its plugin id, or ``<plugin id>.<name>``); ``""`` for
            :data:`CLOSE`.
        at: The button's left edge as a fraction of the bar's width, 0 to 1 (0 when the
            message carries none).
    """

    op: str
    plugin: str = ""
    at: float = 0.0

    @classmethod
    def parse(cls, op: str, data: Mapping[str, Any]) -> Optional[BarEvent]:
        """The event in a routed message (``data["args"]`` after the op), or None if malformed."""
        if op not in OPS:
            return None
        args = data.get("args")
        if not isinstance(args, list) or not all(isinstance(a, str) for a in args):
            return None
        if not OPS[op]:
            return cls(op)
        if not args or not _PLUGIN.match(args[0]):
            return None
        return cls(op, args[0], _fraction(args[1] if len(args) > 1 else ""))


def _fraction(text: str) -> float:
    """A fraction read from the page, clamped to 0..1; 0 when it is not a finite number."""
    try:
        value = float(text)
    except ValueError:
        return 0.0
    if not math.isfinite(value):  # "nan", "inf"
        return 0.0
    return min(max(value, 0.0), 1.0)
