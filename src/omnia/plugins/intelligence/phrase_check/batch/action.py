""" "Fix phrases…" on the Browser's selected notes, from the press to the summary.

Three steps, each on the thread it belongs on:

1. **Read** the selected notes on Anki's collection thread (a quick ``QueryOp``): a snapshot each.
2. **Check** them OFF every Anki thread (``uses_collection=False``): one model call per note can
   take minutes, and holding the collection thread that long would put Anki's "Processing…"
   window over the whole app. Anki's progress window counts the notes; closing it (Esc) stops the
   run between notes.
3. **Write** what was fixed as one undoable ``CollectionOp`` (:class:`~.writer.FixWriter`), then
   say what happened: changed, skipped, failed.

A run the learner stopped still writes the notes it finished, as that same one undo step: their
answers are paid for, and Edit → Undo takes them back if the stop meant "none of it". A profile
close stops it too (:data:`~omnia.core.system.concurrency.shutdown.SHUTDOWN`), at the next note,
and writes nothing: the collection is on its way out.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from omnia.core.components.logs import get_logger
from omnia.core.language.i18n import Text, message_of, shortcut_label, t, tr
from omnia.core.system import anki_compat
from omnia.core.system.concurrency.shutdown import SHUTDOWN, StopSignal
from omnia.plugins.intelligence.phrase_check.batch.run import (
    FixPlan,
    FixRun,
    NoteSnapshot,
)
from omnia.plugins.intelligence.phrase_check.batch.writer import FixWriter
from omnia.plugins.intelligence.phrase_check.fixing import FixTally

logger = get_logger("phrase_check")

#: The undo step's name: Edit → Undo reads "Undo Fix phrases".
UNDO_LABEL = Text("Fix phrases", "Sửa câu")


class FixPhrasesAction:
    """Runs one "Fix phrases…" over a Browser's selection.

    Args:
        run: The rules and the checker, as they are when the learner pressed it.
    """

    def __init__(self, run: FixRun) -> None:
        self._run = run

    def start(self, browser: Any) -> None:
        """Begin with the selection of ``browser`` (which also parents every window it opens)."""
        note_ids = [int(nid) for nid in browser.selectedNotes()]
        if not note_ids:
            self._say(
                browser,
                t(
                    "Omnia: select the notes to fix first.",
                    "Omnia: hãy chọn các note cần sửa trước.",
                ),
            )
            return
        anki_compat.run_in_background(
            lambda: self.snapshots(note_ids),
            on_success=lambda notes: self._check(notes, browser),
            parent=browser,
        )

    @staticmethod
    def snapshots(note_ids: Sequence[int], col: Any = None) -> list[NoteSnapshot]:
        """The notes as they are now (a deleted one is left out). On the collection thread."""
        found = []
        for note_id in note_ids:
            note = anki_compat.get_note_or_none(note_id, col)
            if note is None:
                continue
            found.append(
                NoteSnapshot(
                    note_id=note_id,
                    note_type=anki_compat.note_note_type_name(note),
                    fields={name: str(value) for name, value in note.items()},
                )
            )
        return found

    def _check(self, notes: list[NoteSnapshot], browser: Any) -> None:
        total = len(self._run.pairs(notes))
        if not total:
            self._say(
                browser,
                t(
                    "Omnia: no Phrase Check rule covers these notes' note types. Add one in "
                    "Tools → Omnia → Phrase Check.",
                    "Omnia: chưa có quy tắc Phrase Check nào cho note type của các note này. "
                    "Hãy thêm trong Tools → Omnia → Phrase Check.",
                ),
            )
            return
        # Stopped by the profile close as well as by the learner's Esc: one model call per
        # note, and Anki does not finish closing until this op returns.
        closing = StopSignal()
        SHUTDOWN.register(closing.cancel)

        def checked(plan: FixPlan) -> None:
            SHUTDOWN.unregister(closing.cancel)
            if closing.cancelled:
                logger.info("phrase_check: Fix phrases stopped by the profile closing")
                return
            self._write(plan, browser)

        def failed(exc: Exception) -> None:
            SHUTDOWN.unregister(closing.cancel)
            if closing.cancelled:
                logger.info("phrase_check: Fix phrases stopped by the profile closing")
                return
            self._failed(exc, browser)

        anki_compat.run_in_background(
            lambda: self._run.check(
                notes,
                cancelled=lambda: closing.cancelled or self._cancelled(),
                report=self._report,
            ),
            on_success=checked,
            on_failure=failed,
            parent=browser,
            label=self._progress_text(0, total),
            uses_collection=False,
        )

    def _write(self, plan: FixPlan, browser: Any) -> None:
        if not plan.fixes:
            self._done(plan.tally, browser)
            return
        writer = FixWriter(plan.fixes, tr(UNDO_LABEL))
        anki_compat.run_collection_op(
            writer.write,
            on_success=lambda _changes: self._done(
                plan.tally.written(writer.written, writer.stale), browser
            ),
            on_failure=lambda exc: self._failed(exc, browser),
            parent=browser,
        )

    def _done(self, tally: FixTally, browser: Any) -> None:
        self._say(browser, tr(tally.message(shortcut_label("Ctrl+Z"))))

    def _failed(self, exc: Exception, browser: Any) -> None:
        logger.error("phrase_check: Fix phrases failed", exc_info=exc)
        self._say(
            browser,
            t(
                "Omnia: Fix phrases stopped — {error}",
                "Omnia: Sửa câu đã dừng — {error}",
                error=message_of(exc),
            ),
        )

    @staticmethod
    def _cancelled() -> bool:
        """Whether the learner closed the progress window. Read from the worker, between notes."""
        try:
            return anki_compat.progress_was_cancelled()
        # No window, or Anki going away: nobody can have pressed it.
        except Exception:
            return False

    @classmethod
    def _report(cls, done: int, total: int) -> None:
        """Count the notes in the progress window (from the worker: marshalled to the main
        thread, where a failure must not raise — a cosmetic count is not worth a traceback).
        """

        def show() -> None:
            try:
                anki_compat.progress_update(
                    cls._progress_text(done, total), done, total
                )
            except Exception:  # pragma: no cover - cosmetic, see above
                logger.debug("phrase_check: progress update failed", exc_info=True)

        anki_compat.run_on_main(show)

    @staticmethod
    def _progress_text(done: int, total: int) -> str:
        return t(
            "Omnia: fixing phrases… ({done}/{total})",
            "Omnia: đang sửa câu… ({done}/{total})",
            done=done,
            total=total,
        )

    @staticmethod
    def _say(browser: Any, text: str) -> None:
        from aqt.utils import tooltip

        tooltip(text, period=8000, parent=browser)
