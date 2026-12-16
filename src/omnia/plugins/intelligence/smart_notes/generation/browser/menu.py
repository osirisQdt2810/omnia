"""The Browser's one Smart Notes action, "Generate Smart Fields…" (:class:`GenerateMenu`).

Offered on the Browser's row menu (the selected notes) and on a deck / note-type sidebar node
(every note under it). It asks which fields to make and whether to overwrite what is there
(:class:`~omnia.gui.intelligence.smart_notes.generate.GenerateDialog`), then starts the
resumable job (:class:`~.runner.GenerateJobRunner`): a chunk at a time, in the background, its
progress and Stop on the Smart Notes card, going on after a restart.

Thin Anki glue; the job, its store and its runner test headless.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from typing import TYPE_CHECKING, Any, Optional

from omnia.core.language.i18n import Text, t, tr
from omnia.core.system import anki_compat
from omnia.plugins.intelligence.smart_notes.generation.browser.editor_release import (
    release_browser_editor,
)
from omnia.plugins.intelligence.smart_notes.generation.browser.job import (
    default_overwrite,
)

if TYPE_CHECKING:
    from omnia.plugins.intelligence.smart_notes.config import SmartNotesSettings
    from omnia.plugins.intelligence.smart_notes.generation.browser.runner import (
        GenerateJobRunner,
    )

# Omnia-branded label + hover tip, so the action is unmistakably this add-on's, not another's
# generic "generate".
GEN_LABEL = Text(
    "✨ Omnia · Generate Smart Fields…", "✨ Omnia · Tạo field thông minh…"
)
GEN_TIP = Text(
    "[Omnia] Generate AI fields (text · image · audio) for these notes, in the background; "
    "it goes on after a restart",
    "[Omnia] Tạo field AI (văn bản · hình ảnh · âm thanh) cho các note này, chạy nền; tự "
    "chạy tiếp sau khi khởi động lại",
)


class GenerateMenu:
    """Adds "Generate Smart Fields…" to the Browser's menus and starts the job it asks for.

    Args:
        runner: The resumable job runner.
        settings: Returns the CURRENT Smart Notes settings (main thread).
    """

    def __init__(
        self,
        runner: GenerateJobRunner,
        settings: Callable[[], Optional[SmartNotesSettings]],
    ) -> None:
        self._runner = runner
        self._settings = settings

    def on_browser_menu(self, browser: Any, menu: Any) -> None:
        """Offer it for the Browser's selected notes."""
        action = _branded_action(menu)
        action.triggered.connect(
            lambda: release_browser_editor(
                browser, lambda: self.ask(browser, list(browser.selectedNotes()))
            )
        )
        menu.addSeparator()
        menu.addAction(action)

    def on_sidebar_menu(
        self, tree_view: Any, menu: Any, sidebar_item: Any, *_a: Any
    ) -> None:
        """Offer it for every note under a deck or note-type node."""
        # Anki fires this hook as (tree_view, menu, sidebar_item, index); the trailing args are
        # accepted so a signature tweak across versions cannot break the menu.
        note_ids = _sidebar_note_ids(sidebar_item)
        if note_ids is None:
            return  # not a deck/note-type node
        browser = getattr(tree_view, "browser", None)
        action = _branded_action(menu)
        action.triggered.connect(
            lambda: release_browser_editor(browser, lambda: self.ask(browser, note_ids))
        )
        menu.addSeparator()
        menu.addAction(action)

    def ask(self, parent: Any, note_ids: Sequence[int]) -> None:
        """Ask which fields to make and whether to overwrite, then start the job (main thread)."""
        from omnia.gui.intelligence.smart_notes.generate import GenerateDialog

        settings = self._settings()
        if settings is None or not settings.note_types:
            anki_compat.show_tooltip(
                t(
                    "Omnia: configure smart_notes for a note type first (Tools → Omnia).",
                    "Omnia: hãy thiết lập smart_notes cho một note type trước (Tools → Omnia).",
                )
            )
            return
        note_types, scoped, fields = _scope(settings, note_ids)
        if not scoped or not fields:
            anki_compat.show_tooltip(
                t(
                    "Omnia: no smart_notes config for the selection.",
                    "Omnia: không có thiết lập smart_notes cho phần đã chọn.",
                )
            )
            return
        choice = GenerateDialog.choose(
            parent, fields, len(scoped), default_overwrite(settings)
        )
        if choice is None:
            return
        chosen, overwrite = choice
        problem = self._runner.start(note_types, chosen, scoped, overwrite)
        anki_compat.show_tooltip(
            problem
            or t(
                "Omnia: generating {fields} on {count} note(s) in the background.",
                "Omnia: đang tạo {fields} trên {count} note ở chế độ nền.",
                fields=", ".join(chosen),
                count=len(scoped),
            ),
            period_ms=6000,
        )


def _scope(
    settings: SmartNotesSettings, note_ids: Sequence[int]
) -> tuple[list[str], list[int], list[str]]:
    """``(note types, note ids, fields)``: the notes whose type has a Smart Notes config, in
    the order given, their types, and every field those types generate (first seen first).

    Each type is searched by its id (``mid:``), never ``note:"<name>"``: Anki reads that name
    as a glob, so ``Vocab_EN`` would also claim the notes of ``Vocab EN``.
    """
    ids = ",".join(str(int(nid)) for nid in note_ids)
    if not ids:
        return [], [], []
    note_types: list[str] = []
    found: set[int] = set()
    fields: dict[str, str] = {}
    for config in settings.note_types:
        mid = anki_compat.note_type_id(config.note_type)
        if mid is None:
            continue
        matched = anki_compat.find_note_ids(f"mid:{mid} nid:{ids}")
        if not matched:
            continue
        note_types.append(config.note_type)
        found.update(int(nid) for nid in matched)
        for row in config.generatable_fields():
            fields.setdefault(row.field.strip().lower(), row.field)
    scoped = [int(nid) for nid in dict.fromkeys(note_ids) if int(nid) in found]
    return note_types, scoped, list(fields.values())


def _branded_action(menu: Any) -> Any:
    """A QAction carrying the Omnia label + a hover tooltip, with menu tooltips made visible."""
    from aqt.qt import QAction

    action = QAction(tr(GEN_LABEL), menu)
    action.setToolTip(tr(GEN_TIP))
    action.setStatusTip(tr(GEN_TIP))
    menu.setToolTipsVisible(True)  # QMenu hides action tooltips unless this is on
    return action


def _sidebar_note_ids(sidebar_item: Any) -> Optional[list[int]]:
    """Return the note ids under a deck/note-type sidebar node, or None for other nodes.

    Anki's ``browser_sidebar_will_show_context_menu`` passes the clicked ``SidebarItem``; a
    deck node carries a ``full_name`` (search its cards by ``deck:``) and a note-type node a
    ``name`` (search its NOTES by ``mid:``, the one type of that exact name: a note with no
    card is still the type's). Any other node type isn't a batch target.
    """
    item_type = getattr(sidebar_item, "item_type", None)
    name = str(getattr(item_type, "name", "")).upper()
    if "NOTETYPE" in name:
        mid = anki_compat.note_type_id(str(getattr(sidebar_item, "name", "")))
        return [] if mid is None else anki_compat.find_note_ids(f"mid:{mid}")
    if "DECK" not in name:
        return None
    deck_name = getattr(sidebar_item, "full_name", getattr(sidebar_item, "name", ""))
    query = f'deck:"{anki_compat.escape_search_term(str(deck_name))}"'
    return anki_compat.find_card_note_ids(query)
