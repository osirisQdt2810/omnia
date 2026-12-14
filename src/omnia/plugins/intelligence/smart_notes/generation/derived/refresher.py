"""Bringing a note type's derived rows up to date on every existing note (:class:`DerivedFieldRefresher`).

Published under :data:`DERIVED_REFRESH_SERVICE` while Smart Notes is on. The Sample Library asks
for it by name after it updates a sample: the update may have changed a derived row's tool or
its sources, and the notes already in the collection would otherwise keep values made the old
way until each one happened to be generated again.

The flow, and why each step sits where it does:

1. **Choose the rows** on the main thread (:class:`~.rows.DerivedRows`): the free derived rows,
   forced to overwrite, and the free sound rows that follow them. No row that needs an LLM is
   ever in the run.
2. **Run them off the main thread** (``uses_collection=False``): each note is read on the main
   thread for a moment, generated in the worker, and only the fields whose value changed are
   kept (:class:`~.changes.DerivedPass`). A follower's voice is only called when what it follows
   changed.
3. **Write once** (:class:`~.writer.DerivedWriter`), in one ``CollectionOp``: one undo step for
   the whole refresh, and a field changed meanwhile is left alone.

It shares the batch progress tracker, so a refresh and a batch never run at once: a refresh
asked for while a batch runs waits for it.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import TYPE_CHECKING, Optional

from omnia.core.components.logs import get_logger
from omnia.core.language.i18n import Text, t, tr
from omnia.core.system import anki_compat
from omnia.core.system.concurrency.pool import pooled_dispatch
from omnia.plugins.intelligence.smart_notes.engine import in_deck_scope
from omnia.plugins.intelligence.smart_notes.generation.batch import note_materializer
from omnia.plugins.intelligence.smart_notes.generation.derived.changes import (
    DerivedPass,
    FieldChange,
)
from omnia.plugins.intelligence.smart_notes.generation.derived.rows import DerivedRows
from omnia.plugins.intelligence.smart_notes.generation.derived.writer import (
    DerivedWriter,
)
from omnia.plugins.intelligence.smart_notes.generation.regen import NoteAccess

if TYPE_CHECKING:
    from omnia.core.system.concurrency.progress import JobTracker
    from omnia.plugins.intelligence.smart_notes.config import (
        SmartNotesNoteTypeConfig,
        SmartNotesSettings,
    )
    from omnia.plugins.intelligence.smart_notes.engine import GenerationService

logger = get_logger("smart_notes")

#: The name the refresher is published under (``services.lookup``).
DERIVED_REFRESH_SERVICE = "smart_notes.derived_refresh"

#: How long a refresh waits before asking again while a batch holds the tracker.
_RETRY_MS = 30_000

UNDO_LABEL = Text("Omnia: refresh derived fields", "Omnia: làm mới các field suy ra")


class DerivedFieldRefresher:
    """Re-runs a note type's free derived rows on every note of it, in the background.

    Args:
        settings_provider: Returns the CURRENT Smart Notes settings (main thread).
        service: The generation service.
        tracker: The batch progress tracker, shared so a refresh and a batch never overlap.
    """

    def __init__(
        self,
        settings_provider: Callable[[], Optional[SmartNotesSettings]],
        service: GenerationService,
        tracker: JobTracker,
    ) -> None:
        self._settings_provider = settings_provider
        self._service = service
        self._tracker = tracker
        self._notes = NoteAccess()
        self._closed = False

    def teardown(self) -> None:
        """Stop answering: a retry armed before Smart Notes was turned off does nothing."""
        self._closed = True

    def refresh_note_type(self, note_type: str) -> bool:
        """Start refreshing every note of ``note_type``; main thread only.

        Returns:
            True when a refresh was started or queued behind a running batch; False when the
            note type has no Smart Notes config or no derived row, so there is nothing to do.
        """
        if self._closed:
            return False
        settings = self._settings_provider()
        config = settings.note_type_config(note_type) if settings else None
        run_config = DerivedRows(config).run_config() if config else None
        if settings is None or config is None or run_config is None:
            return False
        if self._tracker.active:

            def retry() -> None:
                self.refresh_note_type(note_type)

            anki_compat.single_shot(_RETRY_MS, retry)
            return True
        query = f'note:"{anki_compat.escape_search_term(note_type)}"'
        note_ids = anki_compat.find_note_ids(query)
        if not note_ids:
            return False
        self._start(note_type, note_ids, config, run_config, settings)
        return True

    # --- the run -----------------------------------------------------------------------------
    def _start(
        self,
        note_type: str,
        note_ids: list[int],
        config: SmartNotesNoteTypeConfig,
        run_config: SmartNotesNoteTypeConfig,
        settings: SmartNotesSettings,
    ) -> None:
        scope = str(settings.overwrite_scope)
        workers = settings.workers()
        self._tracker.start(len(note_ids))
        logger.info(
            "smart_notes: refreshing the derived fields of %d %s note(s)",
            len(note_ids),
            note_type,
        )

        def op() -> list[FieldChange]:
            with pooled_dispatch(workers) as dispatch:
                derived = DerivedPass(
                    self._service, run_config, overwrite_scope=scope, dispatch=dispatch
                )
                return self._changes(note_ids, config, derived)

        anki_compat.run_in_background(
            op,
            on_success=lambda changes: self._write(note_type, changes),
            on_failure=self._failed,
            # Network (a follower's voice) and compute; each note read and media write is
            # handed to the main thread for a moment instead.
            uses_collection=False,
        )

    def _changes(
        self,
        note_ids: list[int],
        config: SmartNotesNoteTypeConfig,
        derived: DerivedPass,
    ) -> list[FieldChange]:
        """Every change the pass finds, note by note; stops early when the learner cancels."""
        changes: list[FieldChange] = []
        for done, note_id in enumerate(note_ids, start=1):
            if self._tracker.cancelled:
                break
            try:
                snapshot = self._notes.read(note_id)
                if in_deck_scope(config, snapshot.deck_ids):
                    changes.extend(
                        derived.changes_for(
                            note_id, snapshot.fields, note_materializer(note_id)
                        )
                    )
            except Exception:  # one note must not stop the others
                logger.exception(
                    "smart_notes: could not refresh the derived fields of note %s",
                    note_id,
                )
            self._tracker.record(done)
        return changes

    def _write(self, note_type: str, changes: list[FieldChange]) -> None:
        if not changes:
            self._done(note_type, DerivedWriter([], ""))
            return
        writer = DerivedWriter(changes, tr(UNDO_LABEL))
        anki_compat.run_collection_op(
            writer.write,
            on_success=lambda _changes: self._done(note_type, writer),
            on_failure=self._failed,
        )

    def _done(self, note_type: str, writer: DerivedWriter) -> None:
        self._tracker.finish()
        logger.info(
            "smart_notes: derived refresh of %s wrote %d field(s) on %d note(s), "
            "%d left alone (changed meanwhile)",
            note_type,
            writer.written,
            writer.notes,
            writer.stale,
        )
        if writer.written:
            message = t(
                "Omnia: updated {fields} field(s) on {notes} {note_type} note(s).",
                "Omnia: đã cập nhật {fields} field trên {notes} note {note_type}.",
                fields=writer.written,
                notes=writer.notes,
                note_type=note_type,
            )
        else:
            message = t(
                "Omnia: your {note_type} notes were already up to date.",
                "Omnia: các note {note_type} của bạn đã được cập nhật sẵn.",
                note_type=note_type,
            )
        anki_compat.show_tooltip(message, period_ms=6000)

    def _failed(self, exc: Exception) -> None:
        self._tracker.finish()
        logger.error("smart_notes: the derived refresh failed", exc_info=exc)
        anki_compat.show_tooltip(
            t(
                "Omnia: refreshing the derived fields failed — see the Omnia log.",
                "Omnia: làm mới các field suy ra bị lỗi — xem log của Omnia.",
            ),
            period_ms=6000,
        )
