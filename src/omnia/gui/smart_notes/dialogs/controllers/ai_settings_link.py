"""The Smart Notes dialog's way into the AI settings window.

Providers, keys, usage and native runtimes used to be the Options modal's "Usage & Keys" tab
and part of its Advanced tab. They are Omnia's now, shared by every AI feature, so Smart Notes
keeps a link in their place: one op that opens the window on the subtab the reader came for.

When the window closes, the catalog this dialog baked may be stale — an endpoint added or
removed there, voices refreshed there — so it is rebuilt and pushed back through
``window.__snCatalogRefreshed``, and every row's pickers are redrawn from it. Only loaded
inside Anki.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from typing import Any

from omnia.gui.smart_notes.dialogs.context import SmartNotesContext


class AiSettingsLinkController:
    """The ``open_ai_settings`` op."""

    def __init__(self, ctx: SmartNotesContext) -> None:
        self._ctx = ctx

    def ops(self) -> dict[str, Callable[..., Any]]:
        """The ``{op_name: handler}`` map this controller owns."""
        return {"open_ai_settings": self.on_open_ai_settings}

    def on_open_ai_settings(self, data: dict[str, Any]) -> None:
        """Open the AI settings window on ``data["tab"]`` (Keys / Native runtimes).

        Deferred with a 0ms timer: a webview dialog opened synchronously from inside this
        webview's bridge callback loads but never composites — the "blank dialog" the settings
        page defers its own windows for.
        """
        from aqt.qt import QTimer

        tab = str(data.get("tab", ""))
        QTimer.singleShot(0, lambda: self._open(tab))

    def _open(self, tab: str) -> None:
        """Show the window modally, then hand this page the catalog as it now stands."""
        from omnia.gui.ai_settings.dialog import open_ai_settings

        open_ai_settings(self._ctx.repo, self._ctx.parent_widget(), tab=tab)
        self._ctx.eval_js(
            f"window.__snCatalogRefreshed({json.dumps(self._ctx.catalog())});"
        )
