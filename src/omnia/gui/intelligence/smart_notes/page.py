"""The Smart Notes page: the per-note-type table, drawn in Smart Notes' pane.

What used to be the Smart Notes window's whole body: it builds the shared
:class:`~omnia.gui.intelligence.smart_notes.context.SmartNotesContext` and the responsibility-grouped
controllers (config table, prompt↔graph sync, authoring, tools, transfer, and the link to the
AI settings), draws the page, and names the ops it answers. The pure row↔config mapping and the
markup live in ``html.py``; each controller is the thin Qt/Anki glue for its slice.

Drawn in the settings window, in Smart Notes' own pane (``gui/shell/kit/embedded``), and by
:class:`~omnia.gui.intelligence.smart_notes.dialog.SmartNotesDialog` for a caller that still opens it
as a window. Only loaded inside Anki.
"""

from __future__ import annotations

import json
from collections.abc import Callable, Mapping
from typing import TYPE_CHECKING, Any, Optional

from omnia import active_voice_cache
from omnia.core.components.logs import get_logger
from omnia.core.system import anki_compat
from omnia.core.system.native_runtimes.venvs import default_manager
from omnia.gui.intelligence.smart_notes.context import SmartNotesContext
from omnia.gui.intelligence.smart_notes.controllers import (
    AiSettingsLinkController,
    AuthoringController,
    ConfigController,
    GraphController,
    TransferController,
    UserToolsController,
)
from omnia.gui.intelligence.smart_notes.document import build_smart_notes_html
from omnia.gui.shell.kit.embedded import EmbeddedPage, FrameHost, PageOp
from omnia.plugins.intelligence.smart_notes.engine import LanguageDetector
from omnia.plugins.intelligence.smart_notes.engine.tools import (
    ToolContext,
    tools_catalog,
)
from omnia.plugins.intelligence.smart_notes.generation.records import SmartNotesStore

if TYPE_CHECKING:
    from omnia.core.components.config import ConfigRepository

logger = get_logger("smart_notes")


class SmartNotesPage(EmbeddedPage):
    """Per-note-type Smart Notes table: the shared context and the controllers.

    Args:
        repo: The config repository (provider config; per-note-type rules are in the store).
        host: Where the page is drawn: its pushes, its redraw, a parent for its native dialogs,
            and the way to the AI settings.
        on_cancel: What Cancel does, given the note type on screen. In a window, it closes the
            window; in its pane (None), it draws the page anew from what is saved, dropping the
            unsaved changes, on the same note type.
    """

    def __init__(
        self,
        repo: ConfigRepository,
        host: FrameHost,
        *,
        on_cancel: Optional[Callable[[str], None]] = None,
    ) -> None:
        # eval_js / parent_widget resolve at call time: a window shell builds this before its
        # webview exists. Per-note-type rules persist in the collection (synced) via the store;
        # provider config (llm/tts) stays in the TOML config via repo; the native-runtime sidecar
        # manager (ADR-005) is built once so install state persists across its ops.
        self._host = host
        self._ctx = SmartNotesContext(
            eval_js=host.eval_js,
            parent_widget=host.parent_widget,
            repo=repo,
            store=SmartNotesStore(),
            native_manager=default_manager(),
            voice_cache=active_voice_cache(),
        )
        self._config = ConfigController(self._ctx, reject=on_cancel or self._discard)
        self._graph = GraphController(self._ctx)
        self._authoring = AuthoringController(self._ctx, self._graph)
        self._ai_settings = AiSettingsLinkController(
            self._ctx, open_pane=host.open_pane
        )
        self._user_tools = UserToolsController(self._ctx)
        self._transfer = TransferController(self._ctx)

    def ops(self) -> Mapping[str, PageOp]:
        """The union of the controllers' ops."""
        return {
            **self._config.ops(),
            **self._graph.ops(),
            **self._authoring.ops(),
            **self._ai_settings.ops(),
            **self._user_tools.ops(),
            **self._transfer.ops(),
        }

    def html(self) -> str:
        """The whole page, populated from what is saved, in Omnia's current language."""
        return self._document("")

    def _document(self, note_type: str) -> str:
        """The whole page as saved, on ``note_type`` (the first note type when it is not one)."""
        from aqt.theme import theme_manager

        return build_smart_notes_html(
            dark=theme_manager.night_mode,
            init=self._initial_state(note_type),
            catalog=self._ctx.catalog(),
            tools=self._tools_payload(),
        )

    def shown(self) -> None:
        """Back on screen: the AI settings may have changed the providers (an endpoint, voices),
        and another feature's pane the tools it offers here (Phrase Check's "Phrase fix").

        The catalog the page baked is rebuilt and pushed through ``window.__snCatalogRefreshed``,
        as it was when the AI settings window closed; the tools catalog through
        ``window.__snToolsRefreshed``.
        """
        self._ctx.eval_js(
            f"window.__snCatalogRefreshed({json.dumps(self._ctx.catalog())});"
        )
        self._ctx.eval_js(
            f"window.__snToolsRefreshed({json.dumps(self._tools_payload())});"
        )

    def close(self) -> None:
        """Drop anything the session staged.

        A Try-it run may have copied a file the user picked into a temp folder so the test could
        resolve a media reference. It is session-scoped by design — nothing should survive the
        page that created it.
        """
        self._user_tools.dispose()

    def _discard(self, note_type: str) -> None:
        """Cancel in its pane: the page again, as saved, on the note type that was on screen."""
        self._host.set_html(self._document(note_type))

    def _tools_payload(self) -> list[dict[str, Any]]:
        """The generation-tools catalog baked into the page for the per-row Tools picker.

        Baked (not fetched) for the same reason as the provider catalog: the first paint must
        not depend on a ``pycmd`` round-trip. Each tool reports what this machine is missing
        against the LIVE context, so the picker can print real advice beside it — which is why
        this needs the provider hub. With a broken provider config there is no hub to ask, and
        the picker degrades to its "no tools available" state (as every other provider-backed
        surface on this page does); ``build_hub`` has already logged why.

        The user's own tools are (re)loaded from ``user_files/tools`` first, so one authored in
        a previous session — or in THIS one, since the Tools tab reloads on save — is offered
        by the per-row picker like any builtin.
        """
        self._user_tools.ensure_loaded()
        hub = self._ctx.build_hub()
        if hub is None:
            return []
        return tools_catalog(
            ToolContext(
                providers=hub,
                # Catalog-only context: nothing here synthesizes speech, so the detector is off
                # (its LLM round-trip would be pure cost on the page's open path).
                detector=LanguageDetector(enabled=False),
                logger=logger,
            )
        )

    def _initial_state(self, note_type: str = "") -> dict[str, Any]:
        """The data baked into the page so it renders populated without an init pycmd.

        Seeds the note-type list + ``note_type``'s load payload (base field, fields, rows,
        providers, options, graph, decks) — the first note type's when ``note_type`` is not one
        of the collection's (a first paint, or one deleted meanwhile). The init pycmd callback is
        unreliable (the bridge channel isn't ready when the page's inline script first runs), so
        the first paint must not depend on it.
        """
        note_types = anki_compat.note_type_names()
        if not note_types:
            return {"note_types": []}
        shown = note_type if note_type in note_types else note_types[0]
        return {
            "note_types": note_types,
            **self._config.load_payload_for(shown),
        }
