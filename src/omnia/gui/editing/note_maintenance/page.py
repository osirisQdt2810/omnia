"""Note Maintenance's settings page: the note types a run covers, their tasks and options.

Drawn in Note Maintenance's own pane of the settings window (``gui/shell/kit/embedded``), under its switch
and its Guide, and by :class:`~omnia.gui.editing.note_maintenance.dialog.NoteMaintenanceSettingsDialog`
for a caller that still opens it as a window. What it shows and what a save writes are decided by
:class:`~omnia.gui.editing.note_maintenance.form.NoteMaintenanceForm`; this module builds the document
and answers the page's ops: ``note_type`` (one note type's tasks, the first time it is shown),
``save`` (sent as each change is made), and ``revert`` (the page drawn anew from what is stored,
after the settings window's Undo put back what a save replaced).

A note type's tasks, their order and their options are one setup: the page saves as it changes,
like every other pane, and sends its whole edit each time, so they are written together.

Imports no ``aqt`` at load: the document is pure string building, and the collection is read
through :mod:`omnia.core.system.anki_compat`, lazily.
"""

from __future__ import annotations

import json
from collections.abc import Callable, Mapping
from typing import Any, Optional

from omnia.core.components.logs import get_logger
from omnia.core.system import anki_compat
from omnia.gui.editing.note_maintenance.form import NoteMaintenanceForm
from omnia.gui.shell.kit.assets import (
    auto_save,
    info_marker,
    note_type_list,
    read_asset,
    script_safe,
    with_i18n,
    with_sender,
    with_tokens,
)
from omnia.gui.shell.kit.embedded import EmbeddedPage, FrameHost, PageOp
from omnia.gui.shell.settings.categories import feature_style

logger = get_logger("note_maintenance")


class CollectionNoteTypes:
    """The collection's note types and their fields; nothing read is fatal (logged, empty)."""

    @staticmethod
    def note_types() -> list[str]:
        """Every note type's name (none when the collection cannot be read)."""
        try:
            return list(anki_compat.note_type_names())
        except Exception:
            logger.exception("note_maintenance: could not read note type names")
            return []

    @staticmethod
    def fields(name: str) -> list[str]:
        """``name``'s fields (none for a note type the collection lacks, or cannot read)."""
        try:
            return list(anki_compat.note_type_field_names(name))
        except Exception:
            logger.exception("note_maintenance: could not read fields of %r", name)
            return []


class NoteMaintenancePage(EmbeddedPage):
    """Note Maintenance's settings, edited in one page and saved as they change.

    Args:
        repo: The ``ConfigRepository`` (read when drawn; written by each save).
        host: Where the page is drawn: it is drawn anew by ``revert``.
        on_saved: Called after a save wrote the settings (the feature is re-applied then).
        before_write: Called with the values a save is about to write, before it writes them
            (the settings window remembers what they replace, for its Undo).
    """

    def __init__(
        self,
        repo: Any,
        host: FrameHost,
        *,
        on_saved: Optional[Callable[[], None]] = None,
        before_write: Optional[Callable[[Mapping[str, Any]], None]] = None,
    ) -> None:
        self._repo = repo
        self._host = host
        self._on_saved = on_saved or (lambda: None)
        self._before_write = before_write
        self._form = self._read()

    def _read(self) -> NoteMaintenanceForm:
        return NoteMaintenanceForm(self._repo, CollectionNoteTypes())

    def html(self) -> str:
        """The page, as stored now, in Omnia's language and Anki's theme."""
        return self._document()

    def _document(self, note_type: str = "") -> str:
        """The page as stored now, on ``note_type``.

        A revert draws it on the note type that was on screen; the page selects the first of
        its list instead when that one is not in it (none was sent, or the Undo took out one
        that was only added).
        """
        from aqt.theme import theme_manager

        return build_note_maintenance_html(
            {**self._form.payload(), "shown": note_type},
            dark=theme_manager.night_mode,
        )

    def ops(self) -> Mapping[str, PageOp]:
        """A note type's tasks, a save, and a redraw."""
        return {
            "note_type": self._on_note_type,
            "save": self._on_save,
            "revert": self._on_revert,
        }

    def _on_note_type(self, data: dict[str, Any]) -> dict[str, Any]:
        return self._form.note_type(str(data.get("name", "")))

    def _on_save(self, data: dict[str, Any]) -> dict[str, Any]:
        """Write; what is stored is read again once it is written.

        The page is not drawn anew: it stays as the learner left it, and the next save is
        merged onto what this one wrote.
        """
        edit = data.get("edit")
        result = self._form.save(
            edit if isinstance(edit, dict) else {}, before_write=self._before_write
        )
        if result.get("saved"):
            self._form = self._read()
            self._on_saved()
        return result

    def _on_revert(self, data: dict[str, Any]) -> dict[str, Any]:
        """The page drawn anew from what is stored, on the same note type."""
        self._form = self._read()
        self._host.set_html(self._document(str(data.get("note_type", ""))))
        return {}


def build_note_maintenance_html(payload: Mapping[str, Any], *, dark: bool) -> str:
    """The page's document: its shell, sheet and script, with ``payload`` baked in.

    The shared note type list (``gui/shell/kit/web/note-type-list.*``), the ⓘ an option's name carries
    when its help says more (``gui/shell/kit/web/info-marker.*``) and the saving as it changes
    (``gui/shell/kit/web/auto-save.js``) come before the page's own.
    """
    list_css, list_js = note_type_list()
    info_css, info_js = info_marker()
    return read_asset(__file__, "web", "page.html").format(
        theme_class="omnia-dark" if dark else "omnia-light",
        hue=feature_style("note_maintenance", "Editing").hue,
        css=with_tokens(
            "\n".join([list_css, info_css, read_asset(__file__, "web", "page.css")])
        ),
        payload=script_safe(json.dumps(payload)),
        js=with_i18n(
            with_sender(
                "\n".join(
                    [
                        list_js,
                        info_js,
                        auto_save(),
                        read_asset(__file__, "web", "page.js"),
                    ]
                )
            )
        ),
    )
