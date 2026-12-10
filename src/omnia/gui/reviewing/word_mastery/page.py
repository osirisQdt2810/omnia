"""Memory Stages' settings page: note types, their thresholds and card templates, and the rest.

Drawn in Memory Stages' own pane of the settings window (``gui/shell/kit/embedded``), under its switch and
its Guide, and by :class:`~omnia.gui.reviewing.word_mastery.dialog.WordMasteryDialog` for a caller that
still opens it as a window. What it shows and what a save writes are decided by
:class:`~omnia.gui.reviewing.word_mastery.form.MemoryStagesForm`; this module builds the document and
answers the page's ops:

* ``note_type`` — one note type's editor, when the page first shows it;
* ``checks`` — its setup check, on the page's edit of it, as the learner changes it;
* ``preview`` — a random card of a template opened in Anki's previewer, asked by the form and
  the swap pairs the page chose, on the edit
  (:class:`~omnia.plugins.reviewing.word_mastery.overlay.preview.PreviewSession`);
* ``help`` — a setting's explanation, read in the page;
* ``guide-link`` — a term's link, or the Terms button: its terms page or the shared glossary,
  read in the guide viewer at the term, with the way back (over this pane in the settings window, in a guide
  window of its own beside a page that is a window itself);
* ``save`` — the check, then the write, sent as each change is made;
* ``revert`` — the page drawn anew from what is stored (after the settings window's Undo put
  back what a save replaced).

The page saves as it changes, like every other pane, and sends its whole edit each time: a note
type's thresholds and its card templates are one setup, judged and written together.

Imports no ``aqt`` at load: the document is pure string building, and the collection is read
through :class:`~omnia.gui.reviewing.word_mastery.inspector.NoteTypeInspector`.
"""

from __future__ import annotations

import json
from collections.abc import Callable, Mapping
from typing import Any, Optional

from omnia.core.components.logs import get_logger
from omnia.core.language import i18n
from omnia.core.language.i18n import t
from omnia.gui.reviewing.word_mastery.form import MemoryStagesForm
from omnia.gui.reviewing.word_mastery.help import HELP_PAGE
from omnia.gui.reviewing.word_mastery.inspector import NoteTypeInspector
from omnia.gui.shell.kit.assets import (
    auto_save,
    note_type_list,
    read_asset,
    script_safe,
    with_i18n,
    with_sender,
    with_tokens,
)
from omnia.gui.shell.kit.embedded import EmbeddedPage, FrameHost, PageOp
from omnia.gui.shell.settings.categories import feature_style
from omnia.plugins.reviewing.word_mastery.overlay.preview import PreviewSession

logger = get_logger("word_mastery")


class MemoryStagesPage(EmbeddedPage):
    """Memory Stages' settings, edited in one page and saved as they change.

    Args:
        repo: The ``ConfigRepository`` (read when drawn; written by each save).
        host: Where the page is drawn: it is drawn anew by ``revert``.
        on_saved: Called after a save wrote the settings (the feature is re-applied then).
        before_write: Called with the values a save is about to write, before it writes them
            (the settings window remembers what they replace, for its Undo).
        answers_graded: Whether something grades typed and chosen answers now (the setup
            check warns when nothing does).
    """

    def __init__(
        self,
        repo: Any,
        host: FrameHost,
        *,
        on_saved: Optional[Callable[[], None]] = None,
        before_write: Optional[Callable[[Mapping[str, Any]], None]] = None,
        answers_graded: Callable[[], bool] = lambda: True,
    ) -> None:
        self._repo = repo
        self._answers_graded = answers_graded
        self._host = host
        self._on_saved = on_saved or (lambda: None)
        self._before_write = before_write
        self._inspector: NoteTypeInspector
        self._form = self._read()
        # The card the preview shows in Anki's previewer, until that window closes.
        self._preview = PreviewSession()
        self._previewed = 0

    def _read(self) -> MemoryStagesForm:
        self._inspector = NoteTypeInspector(self._answers_graded)
        return MemoryStagesForm(self._repo, self._inspector)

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

        return build_memory_stages_html(
            {**self._form.payload(i18n.language()), "shown": note_type},
            dark=theme_manager.night_mode,
        )

    def ops(self) -> Mapping[str, PageOp]:
        """A note type's editor, its check, an explanation, a term, a save, and a redraw."""
        return {
            "note_type": self._on_note_type,
            "checks": self._on_checks,
            "preview": self._on_preview,
            "help": self._on_help,
            "guide-link": self._on_guide_link,
            "save": self._on_save,
            "revert": self._on_revert,
        }

    def _on_note_type(self, data: dict[str, Any]) -> dict[str, Any]:
        return self._form.note_type(str(data.get("name", "")), i18n.language())

    def _on_checks(self, data: dict[str, Any]) -> list[dict[str, Any]]:
        state = data.get("state")
        return self._form.checks(
            str(data.get("name", "")),
            state if isinstance(state, dict) else None,
            i18n.language(),
        )

    def _on_preview(self, data: dict[str, Any]) -> dict[str, Any]:
        """Open a random card of the chosen template in Anki's previewer, asked as chosen.

        Returns:
            ``{"answer": <its answer field's text>}``, or ``{"error": message}``.
        """
        name, template = str(data.get("name", "")), str(data.get("template", ""))
        state = data.get("state")
        plan = self._form.preview_plan(
            name,
            template,
            state if isinstance(state, dict) else None,
            form=data.get("form"),
            front=data.get("front"),
            back=data.get("back"),
        )
        card = self._inspector.preview_card(name, template, avoid=self._previewed)
        if plan is None or card is None:
            return {
                "error": t(
                    "No card of {template} to preview yet.",
                    "Chưa có thẻ {template} nào để xem trước.",
                    template=template,
                )
            }
        try:
            answer = self._preview.show(card, plan)
        except (AttributeError, TypeError):
            logger.exception("word_mastery: could not open Anki's previewer")
            return {
                "error": t(
                    "Anki's previewer could not be opened.",
                    "Không mở được Preview của Anki.",
                )
            }
        self._previewed = int(card.id)
        return {"answer": answer}

    def _on_help(self, data: dict[str, Any]) -> dict[str, Any]:
        return self._form.help(
            str(data.get("kind", "")),
            str(data.get("target", "")),
            i18n.language(),
            data.get("shown"),
        )

    def _on_guide_link(self, data: dict[str, Any]) -> dict[str, Any]:
        """Open the guide page a term's link points at, as a guide's own link opens it.

        The link is read from Memory Stages' guide page (``HELP_PAGE``), so it is checked and
        placed (tab, heading) by the guide catalog like any guide's. In the settings window the
        page it leads to is read over this pane, with the way back to it; in a window of its
        own, a guide window opens beside it, deferred off this bridge callback.
        """
        href = str(data.get("href", ""))[:500]
        if self._host.show_guide_link is not None:
            self._host.show_guide_link(HELP_PAGE, href)
            return {}
        from aqt.qt import QTimer

        from omnia.gui.shell.guides.dialog import open_guide_link

        parent = self._host.parent_widget()
        QTimer.singleShot(0, lambda: open_guide_link(HELP_PAGE, href, parent))
        return {}

    def _on_save(self, data: dict[str, Any]) -> dict[str, Any]:
        """Check, then write; what is stored is read again once it is written.

        The page is not drawn anew: it stays as the learner left it, and the next save is
        judged against what this one wrote.
        """
        edit = data.get("edit")
        result = self._form.save(
            edit if isinstance(edit, dict) else {},
            i18n.language(),
            before_write=self._before_write,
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


def build_memory_stages_html(payload: Mapping[str, Any], *, dark: bool) -> str:
    """The page's document: its shell, sheet and script, with ``payload`` baked in.

    The shared note type list (``gui/shell/kit/web/note-type-list.*``) and the saving as it
    changes (``gui/shell/kit/web/auto-save.js``) come before the page's own.
    """
    list_css, list_js = note_type_list()
    return read_asset(__file__, "web", "page.html").format(
        theme_class="omnia-dark" if dark else "omnia-light",
        hue=feature_style("word_mastery", "Reviewing").hue,
        css=with_tokens(list_css + "\n" + read_asset(__file__, "web", "page.css")),
        payload=script_safe(json.dumps(payload)),
        js=with_i18n(
            with_sender(
                "\n".join(
                    [list_js, auto_save(), read_asset(__file__, "web", "page.js")]
                )
            )
        ),
    )
