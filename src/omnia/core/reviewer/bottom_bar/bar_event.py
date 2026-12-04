"""What the bottom bar's script tells the seam: :class:`BarEvent`, validated (pure).

The bar sends the compact ``pycmd`` form under the seam's own namespace::

    omnia:bottom_bar:hover:<plugin id>:<x>   the pointer went over a button at x
    omnia:bottom_bar:leave:<plugin id>       ... and left it
    omnia:bottom_bar:pin:<plugin id>:<x>     a button with a panel was clicked
    omnia:bottom_bar:close                   Esc in the bar: close every popover

``x`` is the button's left edge in CSS pixels. Both webviews span the window's width, so the
same number places a popover in the card webview right above the button.
"""

from __future__ import annotations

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

_PLUGIN = re.compile(r"[a-z][a-z0-9_]*\Z")
# Wider than any screen: a value past it is not a position.
_MAX_X = 100_000


@dataclass(frozen=True)
class BarEvent:
    """One message from the bar.

    Attributes:
        op: One of :data:`OPS`.
        plugin: The button's plugin id; ``""`` for :data:`CLOSE`.
        x: The button's left edge, in CSS pixels (0 when the message carries none).
    """

    op: str
    plugin: str = ""
    x: int = 0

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
        return cls(op, args[0], _x(args[1] if len(args) > 1 else ""))


def _x(text: str) -> int:
    """A left edge read from the page: a whole number of pixels, clamped; 0 if unreadable."""
    try:
        value = int(float(text))
    except (ValueError, OverflowError):  # "", "nan", "inf"
        return 0
    return min(max(value, 0), _MAX_X)
