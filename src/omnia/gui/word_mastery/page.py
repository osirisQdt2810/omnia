"""Memory Stages' settings page: note types, card template roles, the answer overlay, thresholds.

Drawn in Memory Stages' own pane of the settings window (``gui/shell/kit/embedded``), under its switch and
its Guide, and by :class:`~omnia.gui.word_mastery.dialog.WordMasteryDialog` for a caller that
still opens it as a window. What it shows and what Save writes are decided by
:class:`~omnia.gui.word_mastery.form.MemoryStagesForm`; this module builds the document and
answers the page's ops:

* ``note_type`` — one note type's editor, when the page first shows it;
* ``checks`` — its setup check, on the page's edit of it, as the learner changes it;
* ``help`` — a setting's, a term's or the glossary's explanation, read in the page;
* ``save`` — the check, then the write; ``revert`` — the page drawn anew from what is stored.

Values change together here (a note type's roles and its overlay are one setup, and Save checks
it), so the page keeps a Save bar rather than saving each change as it is made.

Imports no ``aqt`` at load: the document is pure string building, and the collection is read
through :class:`~omnia.gui.word_mastery.inspector.NoteTypeInspector`.
"""

from __future__ import annotations

import json
from collections.abc import Callable, Mapping
from typing import Any, Optional

from omnia.core.language import i18n
from omnia.gui.shell.kit.assets import (
    note_type_list,
    read_asset,
    script_safe,
    with_i18n,
    with_sender,
    with_tokens,
)
from omnia.gui.shell.kit.embedded import EmbeddedPage, FrameHost, PageOp
from omnia.gui.shell.settings.categories import feature_style
from omnia.gui.word_mastery.form import MemoryStagesForm
from omnia.gui.word_mastery.inspector import NoteTypeInspector


class MemoryStagesPage(EmbeddedPage):
    """Memory Stages' settings, edited in one page and saved together.

    Args:
        repo: The ``ConfigRepository`` (read when drawn; written on Save).
        host: Where the page is drawn: it is drawn anew after a save or a revert.
        on_saved: Called after a save wrote the settings (the feature is re-applied then).
    """

    def __init__(
        self,
        repo: Any,
        host: FrameHost,
        *,
        on_saved: Optional[Callable[[], None]] = None,
    ) -> None:
        self._repo = repo
        self._host = host
        self._on_saved = on_saved or (lambda: None)
        self._form = self._read()

    def _read(self) -> MemoryStagesForm:
        return MemoryStagesForm(self._repo, NoteTypeInspector(self._repo))

    def html(self) -> str:
        """The page, as stored now, in Omnia's language and Anki's theme."""
        return self._document(saved=False)

    def _document(self, *, saved: bool, note_type: str = "") -> str:
        """The page as stored now; ``saved`` when it is drawn because a save wrote it.

        A save draws the page anew, so the word that it was saved must be in the new document:
        one written into the old document by the save's callback is gone with it. A save or a
        revert draws it on ``note_type``, the one that was on screen; the page selects the
        first of its list instead when that one is not in it (none was sent, or a revert took
        out one that was only added).
        """
        from aqt.theme import theme_manager

        return build_memory_stages_html(
            {**self._form.payload(i18n.language()), "saved": saved, "shown": note_type},
            dark=theme_manager.night_mode,
        )

    def ops(self) -> Mapping[str, PageOp]:
        """A note type's editor, its check, an explanation, Save, and Revert."""
        return {
            "note_type": self._on_note_type,
            "checks": self._on_checks,
            "help": self._on_help,
            "save": self._on_save,
            "revert": self._on_revert,
        }

    def _on_note_type(self, data: dict[str, Any]) -> dict[str, Any]:
        return self._form.note_type(str(data.get("name", "")), i18n.language())

    def _on_checks(self, data: dict[str, Any]) -> list[str]:
        state = data.get("state")
        return self._form.checks(
            str(data.get("name", "")),
            state if isinstance(state, dict) else None,
            i18n.language(),
        )

    def _on_help(self, data: dict[str, Any]) -> dict[str, Any]:
        return self._form.help(
            str(data.get("kind", "")),
            str(data.get("target", "")),
            i18n.language(),
            data.get("shown"),
        )

    def _on_save(self, data: dict[str, Any]) -> dict[str, Any]:
        """Check, then write; drawn anew from what is stored once it is written."""
        edit = data.get("edit")
        result = self._form.save(
            edit if isinstance(edit, dict) else {},
            i18n.language(),
            force=bool(data.get("force")),
        )
        if result.get("saved"):
            self._form = self._read()
            self._on_saved()
            self._host.set_html(
                self._document(saved=True, note_type=str(data.get("note_type", "")))
            )
        return result

    def _on_revert(self, data: dict[str, Any]) -> dict[str, Any]:
        """Throw the edit away: the page drawn anew from what is stored, on the same note type."""
        self._form = self._read()
        self._host.set_html(
            self._document(saved=False, note_type=str(data.get("note_type", "")))
        )
        return {}

    def shown(self) -> None:
        """Its pane was opened again: a Saved its bar still says is from before, and goes."""
        self._host.eval_js("window.__msShownAgain && window.__msShownAgain();")


def build_memory_stages_html(payload: Mapping[str, Any], *, dark: bool) -> str:
    """The page's document: its shell, sheet and script, with ``payload`` baked in.

    The shared note type list (``gui/shell/kit/web/note-type-list.*``) comes before the page's own.
    """
    list_css, list_js = note_type_list()
    return read_asset(__file__, "web", "settings-page.html").format(
        theme_class="omnia-dark" if dark else "omnia-light",
        hue=feature_style("word_mastery", "Reviewing").hue,
        css=with_tokens(
            list_css + "\n" + read_asset(__file__, "web", "settings-page.css")
        ),
        payload=script_safe(json.dumps(payload)),
        js=with_i18n(
            with_sender(
                list_js + "\n" + read_asset(__file__, "web", "settings-page.js")
            )
        ),
    )
