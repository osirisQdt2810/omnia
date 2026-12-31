"""The Clippers page, drawn in its pane of the settings window (:class:`ClippersPage`).

Everything that belongs to the clippers, in one place: installing each one, the connection
service they reach Anki through (Word Lookup's), and a panel per clipper with its five feature
switches — which buttons it shows — each with what it needs under it: what it looks up, the
Smart Notes toggle for the notes it adds, where a phrase it fixes is saved, and whether Translate
runs. It reads and
writes three components' settings — Word Lookup's profiles, switches and port, Smart Notes'
clipper toggles, Phrase Check's save settings as the fallback — which only the GUI layer may
know together; none of them imports another. Only loaded inside Anki.
"""

from __future__ import annotations

import json
from collections.abc import Callable, Mapping
from typing import Any

from omnia.core.components.logs import get_logger
from omnia.core.system.native_runtimes.venvs import default_manager
from omnia.gui.shell.clippers.document import build_clippers_html
from omnia.gui.shell.clippers.installs import ClipperInstalls
from omnia.gui.shell.clippers.payload import (
    PHRASE_CHECK,
    SMART_NOTES,
    TRANSLATE,
    ClippersPayload,
)
from omnia.gui.shell.clippers.service import ConnectionService
from omnia.gui.shell.clippers.switches import ClipperSwitches
from omnia.gui.shell.kit.deck_creator import DeckCreator
from omnia.gui.shell.kit.embedded import EmbeddedPage, FrameHost, PageOp
from omnia.plugins.general.word_lookup.config import WordLookupSettings
from omnia.plugins.intelligence.smart_notes.clippers.integrations import (
    INTEGRATIONS,
    Integration,
    integration_for_key,
)
from omnia.plugins.intelligence.smart_notes.generation.records import SmartNotesStore

logger = get_logger("clippers")

#: The features a clipper's panel links to, by component id: its pane is opened.
_LINKED = (SMART_NOTES, PHRASE_CHECK, TRANSLATE)


def collection_names() -> dict[str, list[str]]:
    """The collection's deck and note type names, for the save target's boxes.

    Empty lists without a collection (a profile closing): the boxes still take a typed name.
    """
    from omnia.core.system import anki_compat

    try:
        return {
            "decks": [name for _id, name in anki_compat.deck_names()],
            "note_types": anki_compat.note_type_names(),
        }
    except Exception:
        # Boundary: the boxes offer what they can; a failed read must not blank the page.
        logger.exception("clippers: could not list the decks and note types")
        return {"decks": [], "note_types": []}


class ClippersPage(EmbeddedPage):
    """The clippers' page: the service, a panel per clipper, the notes they add.

    Args:
        repo: The config repository: Word Lookup's settings (profiles, switches, port) and
            Phrase Check's save settings.
        host: Where the page is drawn: its pushes, a parent for the lookup dialog, and the way
            to a feature's pane.
        is_active: Whether a component runs now, by id (``PluginManager.is_active``).
        store: Smart Notes' synced settings, where its clipper toggles live.
        names: The collection's deck and note type names (:func:`collection_names`).
    """

    def __init__(
        self,
        repo: Any,
        host: FrameHost,
        *,
        is_active: Callable[[str], bool],
        store: Any = None,
        names: Callable[[], Mapping[str, list[str]]] = collection_names,
    ) -> None:
        self._repo = repo
        self._host = host
        self._is_active = is_active
        self._store = store if store is not None else SmartNotesStore()
        self._names = names
        self._service = ConnectionService(repo)
        self._switches = ClipperSwitches(repo)
        self._installs = ClipperInstalls(host.eval_js, repo, default_manager)

    def html(self) -> str:
        """The whole page, drawn from what is stored and what runs now."""
        from aqt.theme import theme_manager

        return build_clippers_html(
            dark=theme_manager.night_mode, payload=self.payload()
        )

    def ops(self) -> Mapping[str, PageOp]:
        """Install, open or check a clipper; its switches and settings, the port, the toggles."""
        return {
            **self._installs.ops(),
            "configure_lookup": self._on_configure_lookup,
            "apply_port": self._on_apply_port,
            "set_switch": self._on_set_switch,
            "set_save": self._on_set_save,
            "create_deck": self._on_create_deck,
            "set_autogen": self._on_set_autogen,
            "set_discard": self._on_set_discard,
            "open_feature": self._on_open_feature,
        }

    def shown(self) -> None:
        """Back on screen: a feature may have been switched, or a setting changed, elsewhere."""
        self._push()

    def payload(self) -> dict[str, Any]:
        """What the page draws (:class:`ClippersPayload`)."""
        lookup = self._repo.feature_settings("word_lookup")
        return ClippersPayload(
            integrations=INTEGRATIONS,
            lookup=(
                lookup
                if isinstance(lookup, WordLookupSettings)
                else WordLookupSettings()
            ),
            switches={
                integration.key: self._switches.of(integration.key)
                for integration in INTEGRATIONS
            },
            smart_notes=self._store.load(),
            running={key: self._is_active(key) for key in _LINKED},
            counts=self._installs.status_counts(),
            service=self._service.state(),
            names=self._names(),
        ).build()

    # -- ops ------------------------------------------------------------------------------

    def _on_apply_port(self, data: dict[str, Any]) -> dict[str, Any]:
        """Move the service to the port typed, then store it (see :class:`ConnectionService`)."""
        return self._service.apply(data.get("port"))

    def _on_set_switch(self, data: dict[str, Any]) -> dict[str, Any]:
        """Show or hide one of a clipper's buttons; the page is drawn again from the answer.

        Answered with the whole payload: one switch may move another (Regenerate goes off with
        Look words up or New notes), and the page draws what is stored rather than guessing.
        """
        integration = integration_for_key(str(data.get("key", "")))
        saved = integration is not None and self._switches.set_switch(
            integration.key, str(data.get("name", "")), bool(data.get("on"))
        )
        return {"saved": saved, "payload": self.payload()}

    def _on_set_save(self, data: dict[str, Any]) -> dict[str, Any]:
        """Set where a clipper saves a fixed phrase: its deck or its note type."""
        integration = integration_for_key(str(data.get("key", "")))
        saved = integration is not None and self._switches.set_save(
            integration.key, str(data.get("field", "")), data.get("value")
        )
        return {"saved": saved, "payload": self.payload()}

    @staticmethod
    def _on_create_deck(data: dict[str, Any]) -> dict[str, Any]:
        """Make the deck the deck picker's Add deck… names (:class:`DeckCreator`)."""
        return DeckCreator().create(data)

    def _on_set_autogen(self, data: dict[str, Any]) -> dict[str, Any]:
        """Whether Smart Notes fills the notes one clipper adds (its ``auto_generate_integrations``).

        Merged into the stored map, so a clipper key this build does not know keeps its value.
        """
        integration = integration_for_key(str(data.get("key", "")))
        if integration is None:
            return {"saved": False}
        settings = self._store.load()
        toggles = {
            **settings.auto_generate_integrations,
            integration.key: bool(data.get("on")),
        }
        self._store.save(settings.copy(update={"auto_generate_integrations": toggles}))
        return {"saved": True}

    def _on_set_discard(self, data: dict[str, Any]) -> dict[str, Any]:
        """Whether a clipped note Smart Notes could fill nothing of is dropped."""
        settings = self._store.load()
        self._store.save(
            settings.copy(update={"discard_unfilled_clips": bool(data.get("on"))})
        )
        return {"saved": True}

    def _on_open_feature(self, data: dict[str, Any]) -> None:
        """Put a feature a clipper relies on on screen: its own pane, with its switch."""
        pane = str(data.get("id", ""))
        if pane in _LINKED and self._host.open_pane is not None:
            self._host.open_pane(pane, "")

    def _on_configure_lookup(self, data: dict[str, Any]) -> None:
        """Open one clipper's lookup settings (note types, fields, how many), then redraw.

        Each clipper decides for itself which note types are searched and which fields come
        back, so the dialog opens scoped to the clipper whose panel asked. DEFERRED off the
        ``pycmd`` callback: a modal opened synchronously from inside a webview bridge callback
        is left unpainted.
        """
        from aqt.qt import QTimer

        integration = integration_for_key(str(data.get("key", "")).strip())
        if integration is not None:
            QTimer.singleShot(0, lambda: self._open_lookup_dialog(integration))

    def _open_lookup_dialog(self, integration: Integration) -> None:
        from omnia.gui.general.word_lookup.dialog import WordLookupSettingsDialog

        WordLookupSettingsDialog(
            self._repo,
            self._host.parent_widget(),
            client=integration.key,
            client_name=integration.name,
        ).exec()
        self._push()

    def _push(self) -> None:
        """Draw the page again from what is stored and what runs now."""
        self._host.eval_js(
            "window.clippers && window.clippers.update("
            f"{json.dumps(self.payload())});"
        )
