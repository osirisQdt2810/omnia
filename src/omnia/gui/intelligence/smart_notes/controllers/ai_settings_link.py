"""Smart Notes' way into the AI settings and the Clippers page, and its own Model section.

Providers, keys, usage and local models used to be the Options modal's "Usage & Keys" tab
and part of its Advanced tab. They are Omnia's now, shared by every AI feature, so Smart Notes
keeps a link in their place: one op that opens them on the subtab the reader came for. The
clippers used to be its Integrations tab; they have a page of their own now (Clippers), which
its Advanced tab links to the same way. Which
model Smart Notes itself uses is chosen on its own page instead, in the Model section under the
models it shows: ``save_ai_choice`` stores one choice through the shared ``FeatureModels``.

In the settings window that is the AI settings pane, put on screen on that subtab; Smart Notes'
page rebuilds its catalog when its own pane is shown again (``SmartNotesPage.shown``). Where
Smart Notes is a window of its own, the AI settings window opens over it, and when it closes the
catalog — stale if an endpoint was added or removed, or voices refreshed — is rebuilt and pushed
back through ``window.__snCatalogRefreshed``, and every row's pickers are redrawn from it. Only
loaded inside Anki.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from typing import Any, Optional

from omnia.core.language.i18n import t
from omnia.core.system import anki_compat
from omnia.gui.intelligence.smart_notes.context import SmartNotesContext
from omnia.gui.shell.settings.page import AI_FEATURES_PANE, SETTINGS_PANE_PREFIX

#: The AI settings' pane in the settings window: the AI category's settings.
AI_SETTINGS_PANE = SETTINGS_PANE_PREFIX + "AI"
#: The Clippers page's pane in the settings window: the AI category's Features.
CLIPPERS_PANE = AI_FEATURES_PANE.id


class AiSettingsLinkController:
    """The ``open_ai_settings``, ``open_clippers`` and ``save_ai_choice`` ops.

    Args:
        ctx: The page's shared context.
        open_pane: Puts the AI settings pane on screen with a script for its page; None where
            Smart Notes is a window of its own (the AI settings window opens instead).
    """

    def __init__(
        self,
        ctx: SmartNotesContext,
        *,
        open_pane: Optional[Callable[[str, str], None]] = None,
    ) -> None:
        self._ctx = ctx
        self._open_pane = open_pane

    def ops(self) -> dict[str, Callable[..., Any]]:
        """The ``{op_name: handler}`` map this controller owns."""
        return {
            "open_ai_settings": self.on_open_ai_settings,
            "open_clippers": self.on_open_clippers,
            "save_ai_choice": self.on_save_ai_choice,
            "endpoint_models": self.on_endpoint_models,
        }

    def on_endpoint_models(self, data: dict[str, Any]) -> dict[str, Any]:
        """List an endpoint's models for the Model section's pickers (pushed back)."""
        from omnia.core.intelligence.providers.hub.views import ModelListRequest

        return ModelListRequest(self._ctx.repo.llm_settings, self._ctx.eval_js)(data)

    def on_save_ai_choice(self, data: dict[str, Any]) -> dict[str, Any]:
        """Store one of Smart Notes' own model choices; answer with what is in use now.

        Returns:
            ``{"models", "in_use"}`` (the Model section as stored, and what the hero's chips
            show), plus ``"error"`` when nothing was stored.
        """
        answer = self._ctx.model_section().save(self._ctx.repo, data)
        return {**answer, "in_use": self._ctx.models_in_use()}

    def on_open_ai_settings(self, data: dict[str, Any]) -> None:
        """Open the AI settings on ``data["tab"]`` (Keys / Local models).

        In the settings window, their pane, on that subtab. Otherwise their window, deferred
        with a 0ms timer: a webview dialog opened synchronously from inside this webview's
        bridge callback loads but never composites — the "blank dialog" the settings page
        defers its own windows for.
        """
        tab = str(data.get("tab", ""))
        if self._open_pane is not None:
            self._open_pane(
                AI_SETTINGS_PANE,
                f"window.aiSettings && window.aiSettings.showTab({json.dumps(tab)});",
            )
            return
        from aqt.qt import QTimer

        QTimer.singleShot(0, lambda: self._open(tab))

    def on_open_clippers(self, _data: dict[str, Any]) -> None:
        """Put the Clippers page on screen, in the settings window.

        Where Smart Notes is a window of its own there is no pane to open: the page lives only
        in the settings window, so where it is is said instead.
        """
        if self._open_pane is not None:
            self._open_pane(CLIPPERS_PANE, "")
            return
        anki_compat.show_tooltip(
            t(
                "The clippers are set up in Tools → Omnia → AI → Features → Clippers.",
                "Các clipper được thiết lập ở Tools → Omnia → AI → Tính năng → Clipper.",
            )
        )

    def _open(self, tab: str) -> None:
        """Show the window modally, then hand this page the catalog as it now stands."""
        from omnia.gui.intelligence.settings.dialog import open_ai_settings

        open_ai_settings(self._ctx.repo, self._ctx.parent_widget(), tab=tab)
        self._ctx.eval_js(
            f"window.__snCatalogRefreshed({json.dumps(self._ctx.catalog())});"
        )
