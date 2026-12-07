"""The statements the seam runs in Anki's BOTTOM webview: :class:`BarPage` (pure).

The script (``web/bar.js``) keeps a row of buttons right after Anki's Edit button; its look is
``web/bar.css``. Each statement here starts with the library, defined once per page, because
Anki rebuilds that page once per review session and the next statement must bring it back.
"""

from __future__ import annotations

import json
from collections.abc import Sequence
from pathlib import Path
from typing import Any

_WEB = Path(__file__).resolve().parent / "web"
_LIB_JS = (
    (_WEB / "bar.js")
    .read_text(encoding="utf-8")
    .replace("__CSS__", json.dumps((_WEB / "bar.css").read_text(encoding="utf-8")))
)


class BarPage:
    """Builds the bottom webview's statements from button specs (``BarButton.spec``)."""

    @staticmethod
    def upsert_js(spec: dict[str, Any]) -> str:
        """Draw one button, creating the row (in order) when it is missing."""
        return f"{_LIB_JS}\nwindow.omniaBar.upsert({json.dumps(spec)});"

    @staticmethod
    def ensure_js(specs: Sequence[dict[str, Any]]) -> str:
        """Draw every button, unless the row is already on the page."""
        return f"{_LIB_JS}\nwindow.omniaBar.ensure({json.dumps(list(specs))});"

    @staticmethod
    def drop_js(plugin_id: str) -> str:
        """Take one button off (the row goes with the last); nothing on a page without it."""
        return f"window.omniaBar && window.omniaBar.drop({json.dumps(plugin_id)});"

    @staticmethod
    def remove_js() -> str:
        """Take the row, its stylesheet, its listener and the library off the page."""
        return "window.omniaBar && window.omniaBar.remove();"
