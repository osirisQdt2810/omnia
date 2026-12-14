"""The Browser's "Regenerate fields…" action: pick fields, then start a resumable job (:class:`RerunMenu`).

Offered on the Browser's row menu (the selected notes) and on a deck / note-type sidebar node
(every note under it). The notes are narrowed to ONE note type — the first selected note's —
because a job remakes named fields, and a field name means a different row in another type.

Thin Anki glue; the job, its store and its runner test headless.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from typing import TYPE_CHECKING, Any, Optional

from omnia.core.components.logs import get_logger
from omnia.core.language.i18n import Text, t
from omnia.core.system import anki_compat
from omnia.plugins.intelligence.smart_notes.generation.browser_menu import (
    branded_gen_action,
    release_browser_editor,
    sidebar_note_ids,
)
from omnia.plugins.intelligence.smart_notes.generation.records.note_locks import (
    note_type_name,
)

if TYPE_CHECKING:
    from omnia.plugins.intelligence.smart_notes.config import SmartNotesSettings
    from omnia.plugins.intelligence.smart_notes.generation.rerun.runner import (
        RerunJobRunner,
    )

logger = get_logger("smart_notes")

RERUN_LABEL = Text("✨ Omnia · Regenerate fields…", "✨ Omnia · Tạo lại field…")
RERUN_TIP = Text(
    "[Omnia] Make the fields you pick again on these notes, in the background; it resumes "
    "after a restart",
    "[Omnia] Tạo lại các field bạn chọn trên các note này, chạy nền; tự chạy tiếp sau khi "
    "khởi động lại",
)


class RerunMenu:
    """Adds "Regenerate fields…" to the Browser's menus and starts the job it asks for.

    Args:
        runner: The resumable job runner.
        settings: Returns the CURRENT Smart Notes settings (main thread).
    """

    def __init__(
        self,
        runner: RerunJobRunner,
        settings: Callable[[], Optional[SmartNotesSettings]],
    ) -> None:
        self._runner = runner
        self._settings = settings

    def on_browser_menu(self, browser: Any, menu: Any) -> None:
        """Offer it for the Browser's selected notes."""
        action = branded_gen_action(menu, RERUN_LABEL, RERUN_TIP)
        action.triggered.connect(
            lambda: release_browser_editor(
                browser, lambda: self.ask(browser, list(browser.selectedNotes()))
            )
        )
        menu.addAction(action)

    def on_sidebar_menu(
        self, tree_view: Any, menu: Any, sidebar_item: Any, *_a: Any
    ) -> None:
        """Offer it for every note under a deck or note-type node."""
        note_ids = sidebar_note_ids(sidebar_item)
        if note_ids is None:
            return
        browser = getattr(tree_view, "browser", None)
        action = branded_gen_action(menu, RERUN_LABEL, RERUN_TIP)
        action.triggered.connect(
            lambda: release_browser_editor(browser, lambda: self.ask(browser, note_ids))
        )
        menu.addAction(action)

    def ask(self, parent: Any, note_ids: Sequence[int]) -> None:
        """Ask which fields to remake, then start the job (main thread)."""
        from omnia.gui.intelligence.smart_notes.rerun import FieldPicker

        settings = self._settings()
        note_type = _first_note_type(note_ids)
        config = (
            settings.note_type_config(note_type) if settings and note_type else None
        )
        if config is None:
            anki_compat.show_tooltip(
                t(
                    "Omnia: no smart_notes config for the selection.",
                    "Omnia: không có thiết lập smart_notes cho phần đã chọn.",
                )
            )
            return
        term = anki_compat.escape_search_term(note_type)
        ids = ",".join(str(int(nid)) for nid in note_ids)
        scoped = anki_compat.find_note_ids(f'note:"{term}" nid:{ids}')
        fields = [row.field for row in config.generatable_fields()]
        chosen = FieldPicker.choose(parent, note_type, fields, len(scoped))
        if not chosen:
            return
        problem = self._runner.start(note_type, chosen, scoped)
        anki_compat.show_tooltip(
            problem
            or t(
                "Omnia: regenerating {fields} on {count} note(s) in the background.",
                "Omnia: đang tạo lại {fields} trên {count} note ở chế độ nền.",
                fields=", ".join(chosen),
                count=len(scoped),
            ),
            period_ms=6000,
        )


def _first_note_type(note_ids: Sequence[int]) -> str:
    """The note type of the first readable note, or ``""``."""
    for nid in note_ids:
        note = anki_compat.get_note_or_none(int(nid))
        if note is not None:
            return note_type_name(note)
    return ""
