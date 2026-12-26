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
3. **Write as it goes** (:class:`~.writer.DerivedWriter`): every :data:`_SAVE_EVERY` changes and
   once at the end, each in one ``CollectionOp`` and one undo step; a field changed meanwhile is
   left alone. A sound's file is on the disk before its note names it, so a pass that wrote only
   at the end left thousands of files behind each time it was cut short.

It shares the batch progress tracker, so a refresh and a batch never run at once: a refresh
asked for while a batch runs waits for it.

**Cut short, it runs again.** A refresh is noted as pending when it starts
(:class:`~.pending.PendingRefreshes`) and crossed off once it has written, or the learner
stopped it. A profile close stops the pass at the next note and writes nothing more; so does a
collection that is gone, or a main thread that does not answer — once, with one log line, not a
failure per note. Whatever is still pending is run again at the next profile load
(:meth:`DerivedFieldRefresher.resume_pending`), where what was already saved comes out the same
and is not made again.

**Notices.** A short tooltip when the pass starts, every 100 notes and when it ends, with how
many notes were checked and how many failed
(:class:`~omnia.core.system.concurrency.notifier.ProgressNotifier`); the failed notes' ids are
logged once at the end.
"""

from __future__ import annotations

import functools
from collections.abc import Callable
from dataclasses import dataclass, field
from enum import Enum
from typing import TYPE_CHECKING, Any, Optional

from omnia.core.components.logs import get_logger
from omnia.core.language.i18n import Text, t, tr
from omnia.core.system import anki_compat
from omnia.core.system.concurrency.notifier import EVERY_NOTES, ProgressNotifier
from omnia.core.system.concurrency.pool import pooled_dispatch
from omnia.core.system.concurrency.progress import BUSY_RETRY_MS
from omnia.plugins.intelligence.smart_notes.engine import in_deck_scope
from omnia.plugins.intelligence.smart_notes.generation.batch import note_materializer
from omnia.plugins.intelligence.smart_notes.generation.derived.changes import (
    DerivedPass,
    FieldChange,
)
from omnia.plugins.intelligence.smart_notes.generation.derived.pending import (
    PendingRefreshes,
)
from omnia.plugins.intelligence.smart_notes.generation.derived.rows import DerivedRows
from omnia.plugins.intelligence.smart_notes.generation.derived.writer import (
    DerivedWriter,
)
from omnia.plugins.intelligence.smart_notes.generation.records.replaced_media import (
    ReplacedMedia,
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

#: How long one note's read may wait for the main thread before the whole pass gives up (it
#: runs again at the next profile load). Short: a read takes milliseconds, and a main thread
#: that does not answer for this long is one that is closing, not one that is busy.
_READ_TIMEOUT_SECONDS = 10.0

#: How many changed fields are saved at a time: the most a pass cut short can lose.
_SAVE_EVERY = 500

#: How many replaced media files are looked for at a time. Whether a note still names them is
#: answered by reading every note once, so not at each save; a pass cut short leaves at most
#: these behind.
_TRASH_EVERY = 2000


class _Ending(Enum):
    """How a pass over the notes ended."""

    DONE = "done"  # every note was read
    STOPPED = "stopped"  # the learner pressed Stop: what was found is written
    CUT_SHORT = "cut_short"  # closing, or the collection gone: nothing is written


@dataclass
class _Pass:
    """What a pass over the notes found, how it ended, and the notes that failed.

    ``changes`` are those still to write; ``writers`` hold what was handed to the collection.
    """

    total: int
    ending: _Ending = _Ending.DONE
    done: int = 0
    changes: list[FieldChange] = field(default_factory=list)
    failed: list[int] = field(default_factory=list)
    writers: list[DerivedWriter] = field(default_factory=list)
    replaced: list[str] = field(
        default_factory=list
    )  # media to trash, not yet asked about
    unsaved: bool = False  # a save on the way failed: the refresh stays pending


UNDO_LABEL = Text("Omnia: refresh derived fields", "Omnia: làm mới các field suy ra")


class DerivedFieldRefresher:
    """Re-runs a note type's free derived rows on every note of it, in the background.

    Args:
        settings_provider: Returns the CURRENT Smart Notes settings (main thread).
        service: The generation service.
        tracker: The batch progress tracker, shared so a refresh and a batch never overlap.
        pending: Where unfinished refreshes are kept between restarts (none: not kept).
        profile: Returns the open Anki profile's name (defaults to Anki's own).
        notifier: The pass's start / progress / end notices (Anki's tooltip by default).
    """

    def __init__(
        self,
        settings_provider: Callable[[], Optional[SmartNotesSettings]],
        service: GenerationService,
        tracker: JobTracker,
        pending: Optional[PendingRefreshes] = None,
        profile: Optional[Callable[[], str]] = None,
        notifier: Optional[ProgressNotifier] = None,
    ) -> None:
        self._settings_provider = settings_provider
        self._service = service
        self._tracker = tracker
        self._pending = pending
        self._profile = profile or anki_compat.profile_name
        self._notifier = notifier or ProgressNotifier(
            "Refresh derived fields",
            show=lambda text: anki_compat.show_tooltip(text, period_ms=6000),
            succeeded="checked",
        )
        self._notes = NoteAccess()
        self._closed = False
        self._resumed = False

    def teardown(self) -> None:
        """Stop: a pass under way ends at its next note (writing nothing more, kept pending), and a
        retry armed before Smart Notes was turned off does nothing.

        Call it BEFORE the shared tracker is cancelled, so the pass reads the stop as a close
        and not as the learner's Stop.
        """
        self._closed = True

    def resume_pending(self) -> None:
        """Run again, once per profile load, every refresh a close or a crash cut short."""
        if self._closed or self._resumed or self._pending is None:
            return
        self._resumed = True
        for note_type in self._pending.of(self._profile()):
            logger.info(
                "smart_notes: the derived refresh of %s did not finish; running it again",
                note_type,
            )
            self.refresh_note_type(note_type)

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
            self._forget(note_type)
            return False
        if self._pending is not None:
            self._pending.add(self._profile(), note_type)
        if self._tracker.active:

            def retry() -> None:
                self.refresh_note_type(note_type)

            anki_compat.single_shot(BUSY_RETRY_MS, retry)
            return True
        query = f'note:"{anki_compat.escape_search_term(note_type)}"'
        note_ids = anki_compat.find_note_ids(query)
        if not note_ids:
            self._forget(note_type)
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
        self._notifier.started(len(note_ids))
        logger.info(
            "smart_notes: refreshing the derived fields of %d %s note(s)",
            len(note_ids),
            note_type,
        )

        def op() -> _Pass:
            with pooled_dispatch(workers) as dispatch:
                derived = DerivedPass(
                    self._service, run_config, overwrite_scope=scope, dispatch=dispatch
                )
                found = self._changes(note_ids, config, derived)
                # A note whose row broke was read fine but is still a failure to report.
                found.failed = list(
                    dict.fromkeys([*found.failed, *derived.failed_notes])
                )
                return found

        anki_compat.run_in_background(
            op,
            on_success=lambda result: self._ended(note_type, result),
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
    ) -> _Pass:
        """Every change the pass finds, note by note, how the pass ended and what failed.

        Checked before every note: a close (:meth:`teardown`) and the learner's Stop. A
        collection that is gone, or a main thread that does not answer, ends the pass at once
        with one log line: every later note would fail the same way, slowly.
        """
        found = _Pass(len(note_ids))
        for done, note_id in enumerate(note_ids, start=1):
            if self._closed:
                found.ending = _Ending.CUT_SHORT
                return found
            if self._tracker.cancelled:
                found.ending = _Ending.STOPPED
                return found
            try:
                snapshot = self._notes.read(note_id, timeout=_READ_TIMEOUT_SECONDS)
                if in_deck_scope(config, snapshot.deck_ids):
                    found.changes.extend(
                        derived.changes_for(
                            note_id, snapshot.fields, note_materializer(note_id)
                        )
                    )
            except (anki_compat.CollectionClosedError, TimeoutError) as exc:
                logger.warning(
                    "smart_notes: the derived refresh stopped after %d of %d note(s): %s; "
                    "it runs again at the next start",
                    done - 1,
                    len(note_ids),
                    exc,
                )
                found.ending = _Ending.CUT_SHORT
                return found
            except Exception:  # one note must not stop the others
                logger.exception(
                    "smart_notes: could not refresh the derived fields of note %s",
                    note_id,
                )
                found.failed.append(note_id)
            found.done = done
            self._tracker.record(done)
            if len(found.changes) >= _SAVE_EVERY:
                self._save_so_far(found)
            if done % EVERY_NOTES == 0:  # the only counts a notice can be about
                anki_compat.run_on_main(
                    functools.partial(self._notifier.progress, done, len(found.failed))
                )
        return found

    def _ended(self, note_type: str, found: _Pass) -> None:
        if found.ending is _Ending.CUT_SHORT or self._closed:
            # Nothing more written, kept pending: the next profile load goes on from here.
            self._tracker.finish()
            return
        self._write(note_type, found)

    def _forget(self, note_type: str) -> None:
        if self._pending is not None:
            self._pending.remove(self._profile(), note_type)

    def _next_writer(self, found: _Pass) -> DerivedWriter:
        """A writer for the changes found since the last one."""
        writer = DerivedWriter(found.changes, tr(UNDO_LABEL))
        found.writers.append(writer)
        found.changes = []
        return writer

    @staticmethod
    def _save(found: _Pass, writer: DerivedWriter, last: bool, col: Any) -> Any:
        """Write one part and trash what it replaced, some parts at a time (collection thread)."""
        changes = writer.write(col)
        found.replaced += writer.replaced
        if last or len(found.replaced) >= _TRASH_EVERY:
            ReplacedMedia.trash(found.replaced, col)
            found.replaced = []
        return changes

    def _save_so_far(self, found: _Pass) -> None:
        """Hand what the pass has found to the collection and go on (worker thread).

        Nothing waits for it: the writer leaves alone any field that changed since it was read.
        """
        writer = self._next_writer(found)

        def failed(exc: Exception) -> None:
            found.unsaved = True
            logger.error(
                "smart_notes: could not save part of the derived refresh", exc_info=exc
            )

        def save() -> None:
            if self._closed:
                return
            anki_compat.run_collection_op(
                functools.partial(self._save, found, writer, False),
                on_success=lambda _changes: None,
                on_failure=failed,
            )

        anki_compat.run_on_main(save)

    def _write(self, note_type: str, found: _Pass) -> None:
        if not found.changes and not found.writers:
            self._done(note_type, found)
            return
        # Also with nothing left: the saves on the way are queued before this one.
        anki_compat.run_collection_op(
            functools.partial(self._save, found, self._next_writer(found), True),
            on_success=lambda _changes: self._done(note_type, found),
            on_failure=self._failed,
        )

    def _done(self, note_type: str, found: _Pass) -> None:
        self._tracker.finish()
        if not found.unsaved:
            self._forget(note_type)
        notes = sum(writer.notes for writer in found.writers)
        logger.info(
            "smart_notes: derived refresh of %s wrote %d field(s) on %d note(s), "
            "%d left alone (changed meanwhile); %d of %d note(s) checked, %d failed",
            note_type,
            sum(writer.written for writer in found.writers),
            notes,
            sum(writer.stale for writer in found.writers),
            found.done,
            found.total,
            len(found.failed),
        )
        if found.failed:
            logger.warning(
                "smart_notes: %d note(s) failed the derived refresh; search the Browser "
                "for them: nid:%s",
                len(found.failed),
                ",".join(str(nid) for nid in found.failed),
            )
        self._notifier.finished(
            found.done,
            len(found.failed),
            stopped=found.ending is _Ending.STOPPED,
            outcome=(f"{notes:,} note(s) updated" if notes else "no field changed"),
        )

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
