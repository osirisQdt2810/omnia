"""Generating many notes from the Browser: its selection, or every note under a sidebar node."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any, Optional

from omnia.core.language.i18n import Text, t
from omnia.core.system.concurrency.progress import JobTracker
from omnia.plugins.intelligence.smart_notes.engine import GenerationService
from omnia.plugins.intelligence.smart_notes.generation.batch import (
    BatchGenerator,
    BatchSummary,
)
from omnia.plugins.intelligence.smart_notes.generation.browser_menu import (
    branded_gen_action,
    release_browser_editor,
    sidebar_note_ids,
)
from omnia.plugins.intelligence.smart_notes.generation.progress import surface_for

#: How far a background batch has got, for anyone drawing it.
#:
#: Module-level rather than per-instance, and that is the point rather than convenience.
#: ``PluginManager.reload`` rebuilds the plugin object — saving a setting is enough to do it —
#: and a tracker owned by the instance would be replaced mid-batch by an empty one, so a running
#: generation would appear to have stopped. A batch outlives the object that started it, so what
#: reports on it has to as well.
BATCH_PROGRESS = JobTracker(Text("Generating", "Đang tạo"))


class BrowserBatch:
    """The Browser's "generate" actions, and the one batch they may run at a time.

    Args:
        service: The generation service now (None while the feature is off).
        settings: The Smart Notes settings, read fresh (None while the feature is off).
    """

    def __init__(
        self,
        service: Callable[[], Optional[GenerationService]],
        settings: Callable[[], Any],
    ) -> None:
        self._service = service
        self._settings = settings

    def on_browser_menu(self, browser: Any, menu: Any) -> None:
        """Offer "generate" for the Browser's selected notes."""
        action = branded_gen_action(menu)
        action.triggered.connect(lambda: self.generate_for_browser(browser))
        menu.addSeparator()
        menu.addAction(action)

    def generate_for_browser(self, browser: Any) -> None:
        """Generate the Browser's selected notes, once its open note is let go."""
        from aqt.utils import tooltip

        if not self._settings().note_types:
            tooltip(
                t(
                    "Omnia: configure smart_notes for a note type first (Tools → Omnia).",
                    "Omnia: hãy thiết lập smart_notes cho một note type trước (Tools → Omnia).",
                )
            )
            return
        release_browser_editor(browser, lambda: self.run(list(browser.selectedNotes())))

    def on_sidebar_menu(
        self, _tree_view: Any, menu: Any, sidebar_item: Any, *_a: Any
    ) -> None:
        """Offer "generate" for every note under a deck or note-type node."""
        # Anki fires this hook as (tree_view, menu, sidebar_item, index); accept the trailing
        # args defensively so a signature tweak across versions can't break the menu.
        note_ids = sidebar_note_ids(sidebar_item)
        if note_ids is None:
            return  # not a deck/note-type node
        action = branded_gen_action(menu)
        browser = getattr(_tree_view, "browser", None)
        action.triggered.connect(
            lambda: release_browser_editor(browser, lambda: self.run(note_ids))
        )
        menu.addSeparator()
        menu.addAction(action)

    def run(self, note_ids: list[int]) -> None:
        """Generate ``note_ids`` as one batch, unless another is already running."""
        from aqt.utils import tooltip

        service = self._service()
        settings = self._settings()
        if service is None or not settings.note_types or not note_ids:
            tooltip(
                t(
                    "Omnia: no smart_notes config for the selection.",
                    "Omnia: không có thiết lập smart_notes cho phần đã chọn.",
                )
            )
            return
        if BATCH_PROGRESS.active:
            # One at a time. Two batches would share one tracker, so the bar would report
            # whichever started last while both spent the provider budget.
            tooltip(
                t(
                    "Omnia: a batch is already running.",
                    "Omnia: đang có một lượt chạy hàng loạt.",
                )
            )
            return
        BatchGenerator(service, settings).run(
            [int(nid) for nid in note_ids],
            self._on_done,
            surface=surface_for(
                background=settings.batch_in_background, tracker=BATCH_PROGRESS
            ),
        )

    @staticmethod
    def _on_done(summary: BatchSummary) -> None:
        from aqt.utils import tooltip

        tooltip(f"Omnia: {summary.message()}")
