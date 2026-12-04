"""The bottom bar's popovers in the CARD webview: :class:`Popover` builds their statements (pure).

Anki's bottom webview is only as tall as its buttons, so a panel or a tip opened from a bar
button is drawn in the card webview, fixed to its bottom edge (the top of the bar) and opening
upward, at the button's left edge (``web/popover.js``).

A plugin whose button has a panel draws that panel itself, as an element of its own in the card
webview marked ``data-omnia-panel="<plugin id>"``, and prepends :data:`POPOVER_CSS` to its
stylesheet: that keeps the element hidden until the popover opens it, and pins it above the bar
while it is open. The popover only shows, places and hides it.
"""

from __future__ import annotations

import json
from pathlib import Path

_WEB = Path(__file__).resolve().parent / "web"

#: The rules a panel's stylesheet starts with (see the module docstring). ``!important``: the
#: popover owns an open panel's place, whatever the panel's own sheet says about its element.
POPOVER_CSS = (
    "[data-omnia-panel]:not([data-omnia-open]) { display: none !important; }\n"
    "[data-omnia-panel][data-omnia-open] { position: fixed !important; "
    "top: auto !important; right: auto !important; bottom: 8px !important; "
    "max-height: calc(100vh - 16px); overflow-y: auto; }\n"
)

_LIB_JS = (
    (_WEB / "popover.js")
    .read_text(encoding="utf-8")
    .replace("__CSS__", json.dumps((_WEB / "popover.css").read_text(encoding="utf-8")))
)


class Popover:
    """The statements that open and close the bar's popovers in the card webview.

    An opening statement carries the library (defined once per page); a closing one is a no-op
    on a page that never had a popover.
    """

    @staticmethod
    def peek_js(plugin_id: str, x: int) -> str:
        """Open ``plugin_id``'s panel at ``x`` while the pointer is on its button."""
        return Popover._call("peek", plugin_id, x)

    @staticmethod
    def unpeek_js(plugin_id: str) -> str:
        """The pointer left the button: close the panel unless a click keeps it open."""
        return Popover._guarded("unpeek", plugin_id)

    @staticmethod
    def pin_js(plugin_id: str, x: int) -> str:
        """A click on the button: keep its panel open at ``x``, or close it if it was kept."""
        return Popover._call("pin", plugin_id, x)

    @staticmethod
    def close_js(plugin_id: str = "") -> str:
        """Close ``plugin_id``'s panel, or (no id) every panel and the tip."""
        return Popover._guarded("close", plugin_id)

    @staticmethod
    def tip_js(text: str, x: int) -> str:
        """Show ``text`` in the tip above the bar, at ``x``."""
        return Popover._call("tip", text, x)

    @staticmethod
    def untip_js() -> str:
        """Hide the tip."""
        return Popover._guarded("untip")

    @staticmethod
    def remove_js() -> str:
        """Close everything, then take the tip, its stylesheet, the listeners and the library."""
        return Popover._guarded("remove")

    @staticmethod
    def _call(name: str, *args: object) -> str:
        values = ", ".join(json.dumps(arg) for arg in args)
        return f"{_LIB_JS}\nwindow.omniaBarPopover.{name}({values});"

    @staticmethod
    def _guarded(name: str, *args: object) -> str:
        values = ", ".join(json.dumps(arg) for arg in args)
        return f"window.omniaBarPopover && window.omniaBarPopover.{name}({values});"
