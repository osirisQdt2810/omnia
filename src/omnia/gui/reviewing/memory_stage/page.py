"""Memory Stages' settings page: note types, their thresholds and card templates, and the rest.

Drawn in Memory Stages' own pane of the settings window (``gui/shell/kit/embedded``), under its switch and
its Guide, and by :class:`~omnia.gui.reviewing.memory_stage.dialog.MemoryStageDialog` for a caller that
still opens it as a window. What it shows and what a save writes are decided by
:class:`~omnia.gui.reviewing.memory_stage.form.MemoryStagesForm`; this module builds the document and
answers the page's ops:

* ``note_type`` — one note type's editor, when the page first shows it;
* ``checks`` — its setup check, on the page's edit of it, as the learner changes it;
* ``journey`` — a card template's journey preview over the window: a random card of it, review
  after simulated review, on the edit
  (:class:`~omnia.gui.reviewing.memory_stage.journey.JourneyPreview`);
* ``rule_check`` — a Level-2 target's custom rule (Regex, Python) checked on real notes, a
  Python one stored on this computer once it passes (:class:`~omnia.gui.shell.settings.form.controls.item_rules.RuleCheck`);
* ``level_preview`` — Level 2's live preview: a note's items per target, on the edit
  (:class:`~.level_two.ItemPreview`); ``play`` plays one item's sound;
* ``help`` — a setting's explanation, read in the page;
* ``guide-link`` — a term's link, or the Terms button: its terms page or the shared glossary,
  read in the guide viewer at the term, with the way back (over this pane in the settings window, in a guide
  window of its own beside a page that is a window itself);
* ``save`` — the check, then the write, sent as each change is made (a note type's row's On/Off
  too: the edit says which listed note types are switched off);
* ``copy`` — one note type's setup copied onto another (``{from, to, replace}``) from its row's
  Copy to, after the same check on the target; one managed already answers ``{exists}`` until
  asked with ``replace``;
* ``revert`` — the page drawn anew from what is stored (after the settings window's Undo put
  back what a save replaced).

The page saves as it changes, like every other pane, and sends its whole edit each time: a note
type's thresholds and its card templates are one setup, judged and written together.

Imports no ``aqt`` at load: the document is pure string building, and the collection is read
through :class:`~omnia.gui.reviewing.memory_stage.inspector.NoteTypeInspector`.
"""

from __future__ import annotations

import json
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Any, Optional

from omnia.core.components.logs import get_logger
from omnia.core.language import i18n
from omnia.core.language.i18n import t
from omnia.core.language.notes.items import ExtractionRule, ItemReader
from omnia.core.language.notes.items.custom_rules import CodeStore
from omnia.gui.reviewing.memory_stage.form import MemoryStagesForm
from omnia.gui.reviewing.memory_stage.help import HELP_PAGE
from omnia.gui.reviewing.memory_stage.inspector import NoteTypeInspector
from omnia.gui.reviewing.memory_stage.journey import JourneyPreview
from omnia.gui.reviewing.memory_stage.level_two import ItemPreview
from omnia.gui.shell.kit.assets import (
    auto_save,
    copy_picker,
    item_rule,
    note_type_list,
    popup_layer,
    read_asset,
    script_safe,
    with_i18n,
    with_sender,
    with_tokens,
)
from omnia.gui.shell.kit.embedded import EmbeddedPage, FrameHost, PageOp
from omnia.gui.shell.settings.categories import feature_style
from omnia.gui.shell.settings.form.controls.item_rules import RuleCheck
from omnia.plugins.reviewing.memory_stage.config import CODE_FOLDER
from omnia.plugins.reviewing.memory_stage.sound.speech import ItemSpeech

#: The page's script, in the order it is joined (one IIFE: the first piece opens it, the last
#: closes it).
SCRIPTS = (
    "01-frame.js",
    "02-note-type.js",
    "03-template.js",
    "04-level-two.js",
    "05-saving.js",
)

logger = get_logger("memory_stage")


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
        providers: The provider hub, for an item the preview speaks (None: nothing is spoken).
        user_files: Where the learner's Python rules are kept, in its
            :data:`~omnia.plugins.reviewing.memory_stage.config.CODE_FOLDER` (the add-on's
            ``user_files`` by default).
    """

    def __init__(
        self,
        repo: Any,
        host: FrameHost,
        *,
        on_saved: Optional[Callable[[], None]] = None,
        before_write: Optional[Callable[[Mapping[str, Any]], None]] = None,
        answers_graded: Callable[[], bool] = lambda: True,
        providers: Optional[Callable[[], Any]] = None,
        user_files: Optional[Path] = None,
    ) -> None:
        self._repo = repo
        self._answers_graded = answers_graded
        folder = user_files or _user_files()
        self._rules = RuleCheck(CodeStore(folder / CODE_FOLDER))
        self._preview = ItemPreview(
            ItemReader.in_folder(folder, CODE_FOLDER),
            ItemSpeech(providers) if providers is not None else None,
        )
        self._host = host
        self._on_saved = on_saved or (lambda: None)
        self._before_write = before_write
        self._inspector: NoteTypeInspector
        self._form = self._read()
        # The journey preview covering the window, while it is shown.
        self._journey: Optional[JourneyPreview] = None

    def _read(self) -> MemoryStagesForm:
        self._inspector = NoteTypeInspector(self._answers_graded)
        return MemoryStagesForm(self._repo, self._inspector, rules=self._rules)

    def html(self) -> str:
        """The page, as stored now, in Omnia's language and Anki's theme."""
        return self._document()

    def _document(self, note_type: str = "", tabs: Any = None, notice: str = "") -> str:
        """The page as stored now, on ``note_type``, each note type on its card template ``tabs``.

        A revert draws it on the note type that was on screen; the page selects the first of
        its list instead when that one is not in it (none was sent, or the Undo took out one
        that was only added). ``tabs`` (``{note type: card template}``) is the tab each note
        type showed; a template it no longer has shows its first. ``notice`` is said in the
        page's status line (a copy, in a window with no settings window around it).
        """
        from aqt.theme import theme_manager

        shown_tabs = (
            {str(k): str(v) for k, v in tabs.items()} if isinstance(tabs, dict) else {}
        )
        return build_memory_stages_html(
            {
                **self._form.payload(i18n.language()),
                "shown": note_type,
                "tabs": shown_tabs,
                "notice": notice,
            },
            dark=theme_manager.night_mode,
        )

    def ops(self) -> Mapping[str, PageOp]:
        """A note type's editor, its check, an explanation, a term, a save, and a redraw."""
        return {
            "note_type": self._on_note_type,
            "checks": self._on_checks,
            "journey": self._on_journey,
            "rule_check": self._on_rule_check,
            "level_preview": self._on_level_preview,
            "play": self._on_play,
            "help": self._on_help,
            "guide-link": self._on_guide_link,
            "save": self._on_save,
            "copy": self._on_copy,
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

    def _on_journey(self, data: dict[str, Any]) -> dict[str, Any]:
        """Cover the window with a card template's journey preview, on the page's edit.

        Returns:
            ``{}`` once it is shown, or ``{"error": message}``.
        """
        name, template = str(data.get("name", "")), str(data.get("template", ""))
        state = data.get("state")
        setup = self._form.preview_setup(
            name, state if isinstance(state, dict) else None
        )
        spec = setup.spec(template) if setup is not None else None
        if setup is None or spec is None or self._host.cover is None:
            return {"error": self._no_card(template)}
        self.close()
        journey = JourneyPreview(
            policy=setup.policy,
            spec=spec,
            pick_card=lambda avoid: self._inspector.preview_card(
                name, template, avoid=avoid
            ),
            styles=self._form.style_names(i18n.language()),
        )
        try:
            shown = journey.open(self._host.cover, self._host.parent_widget())
        # Broad at the UI boundary: the card view is Anki's, and whatever it raises must
        # leave the settings on screen with a word, not an error dialog over them.
        except Exception:
            logger.exception("memory_stage: could not show the journey preview")
            journey.close()
            return {
                "error": t(
                    "The preview could not be shown (see the log).",
                    "Không hiện được bản xem trước (xem log).",
                )
            }
        if not shown:
            return {"error": self._no_card(template)}
        self._journey = journey
        return {}

    def _on_rule_check(self, data: dict[str, Any]) -> dict[str, Any]:
        """Check a Level-2 target's custom rule on the first notes filling its field."""
        name = str(data.get("name", ""))
        field = str(data.get("field", ""))
        posted = data.get("rule")
        items = data.get("items")
        fields = [
            note[field]
            for note in self._inspector.sample_notes(name)
            if str(note.get(field, "") or "").strip()
        ]
        return self._rules.check(
            str(data.get("kind", "")),
            posted if isinstance(posted, dict) else {},
            fields,
            ExtractionRule.of(items),
        )

    def _on_level_preview(self, data: dict[str, Any]) -> dict[str, Any]:
        """A note's Level-2 items per target, on the page's edit of the template."""
        name, template = str(data.get("name", "")), str(data.get("template", ""))
        state = data.get("state")
        setup = self._form.preview_setup(
            name, state if isinstance(state, dict) else None
        )
        spec = setup.spec(template) if setup is not None else None
        if spec is None:
            return {"note": 0, "targets": []}
        avoid = data.get("avoid")
        return self._preview.note(
            spec.level_two,
            self._inspector.sample_rows(name),
            avoid if isinstance(avoid, int) else 0,
        )

    def _on_play(self, data: dict[str, Any]) -> dict[str, Any]:
        """Play a previewed item's sound: its clip, or its spoken copy."""
        return self._preview.play(
            str(data.get("clip", "") or ""), str(data.get("text", "") or "")
        )

    @staticmethod
    def _no_card(template: str) -> str:
        return t(
            "No card of {template} to preview yet.",
            "Chưa có thẻ {template} nào để xem trước.",
            template=template,
        )

    def close(self) -> None:
        """The journey preview goes, if it is shown (the window or the page is going)."""
        journey, self._journey = self._journey, None
        if journey is not None:
            journey.close()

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

    def _on_copy(self, data: dict[str, Any]) -> dict[str, Any]:
        """Copy one note type's setup onto another; the page is drawn anew on the target."""
        result = self._form.copy(
            str(data.get("from", "")),
            str(data.get("to", "")),
            i18n.language(),
            replace=data.get("replace") is True,
            before_write=self._before_write,
        )
        if result.get("copied"):
            self._form = self._read()
            self._on_saved()
        return result

    def _on_revert(self, data: dict[str, Any]) -> dict[str, Any]:
        """The page drawn anew from what is stored, on the same note type and card templates."""
        self._form = self._read()
        notice = data.get("notice")
        self._host.set_html(
            self._document(
                str(data.get("note_type", "")),
                data.get("tabs"),
                notice if isinstance(notice, str) else "",
            )
        )
        return {}


def build_memory_stages_html(payload: Mapping[str, Any], *, dark: bool) -> str:
    """The page's document: its shell, sheet and script, with ``payload`` baked in.

    The shared note type list (``gui/shell/kit/web/note-type-list.*``, with its row buttons), its
    rows' Copy to (``gui/shell/kit/web/copy-picker.*``, after the popup layer it draws in), the
    rule editor of a Level 2 answer (``gui/shell/kit/web/item-rule.*``) and the saving as it
    changes (``gui/shell/kit/web/auto-save.js``) come before the page's own.
    """
    sheets = [
        note_type_list()[0],
        copy_picker()[0],
        item_rule()[0],
        read_asset(__file__, "web", "page.css"),
    ]
    return read_asset(__file__, "web", "page.html").format(
        theme_class="omnia-dark" if dark else "omnia-light",
        hue=feature_style("memory_stage", "Reviewing").hue,
        css=with_tokens("\n".join(sheets)),
        payload=script_safe(json.dumps(payload)),
        js=document_script(),
    )


def document_script() -> str:
    """The document's whole script: the kit's pieces, then the page's own, in Omnia's language."""
    scripts = [
        note_type_list()[1],
        popup_layer(),
        copy_picker()[1],
        item_rule()[1],
        auto_save(),
        page_script(),
    ]
    return with_i18n(with_sender("\n".join(scripts)))


def page_script() -> str:
    """The page's own script: its pieces (:data:`SCRIPTS`), joined in order."""
    return "\n".join(read_asset(__file__, "web", name) for name in SCRIPTS)


def _user_files() -> Path:
    """``user_files`` of the installed add-on (read when the page is built)."""
    from omnia import addon_user_files_dir

    return addon_user_files_dir()
