"""The note a regeneration reads and writes, touched only on Anki's main thread (:class:`NoteAccess`)."""

from __future__ import annotations

import threading
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any, Optional, TypeVar

from omnia.core.system import anki_compat
from omnia.core.system.anki_compat import CollectionClosedError
from omnia.core.system.concurrency.shutdown import SHUTDOWN
from omnia.plugins.intelligence.smart_notes.generation.records.gen_status import (
    GenerationStatus,
    NoteMarks,
)
from omnia.plugins.intelligence.smart_notes.generation.records.note_locks import (
    GeneratedNoteWriter,
    note_fields,
    note_type_name,
)
from omnia.plugins.intelligence.smart_notes.generation.records.replaced_media import (
    ReplacedMedia,
)

if TYPE_CHECKING:
    from omnia.plugins.intelligence.smart_notes.config import (
        SmartNotesFieldRule,
    )
    from omnia.plugins.intelligence.smart_notes.engine import GenerationResult


_T = TypeVar("_T")


# A collection read/write handed to the Qt main thread gets this long before the caller gives
# up. Far longer than the read-only lookup service allows itself (5s), because by the time the
# write-back runs the provider budget has ALREADY been spent — abandoning the result to keep an
# HTTP response snappy would charge the user for nothing. A genuinely wedged main thread still
# degrades to an error instead of parking a worker thread forever.
_MAIN_THREAD_TIMEOUT_SECONDS = 30.0
# How often a wait for the main thread looks up to see whether the profile is closing: a close
# ends the wait at once rather than after the whole timeout.
_CLOSING_POLL_SECONDS = 0.25


@dataclass(frozen=True)
class NoteSnapshot:
    """A note read on the Qt main thread, flattened so a worker thread may use it safely.

    Holding the Anki ``Note`` itself would be the bug this class exists to prevent: the
    generation that follows runs for as long as the providers take, on a thread that must not
    touch the collection.
    """

    note_id: int
    note_type: str
    fields: dict[str, str]
    deck_ids: list[int]
    marks: NoteMarks = field(default_factory=NoteMarks)


class NoteAccess:
    """Every collection read and write a regeneration makes, marshalled onto the main thread.

    The regeneration service is called from an HTTP worker and a background op; Anki's
    collection may only be touched from the Qt main thread, so each read and write is handed
    over and awaited. Provider calls never come through here: they stay on the calling thread.
    """

    def on_main(
        self,
        work: Callable[[], _T],
        timeout: Optional[float] = None,
    ) -> _T:
        """Run ``work`` on the Qt main thread and return its value (or re-raise its exception).

        Anki's collection may only be touched from the main thread, and the regeneration service is
        called from an HTTP worker — so the work is handed over and awaited. Called ON the main thread
        it simply runs inline (``taskman.run_on_main`` emits a same-thread Qt signal, which is a
        direct connection), so there is no deadlock here to avoid.

        Args:
            work: What to run there.
            timeout: How long to wait for it, in seconds (default
                :data:`_MAIN_THREAD_TIMEOUT_SECONDS`).

        Raises:
            CollectionClosedError: The profile is closing: nothing is handed over, and a wait
                already under way ends at once.
            TimeoutError: The main thread did not run the work within ``timeout``.
        """
        if SHUTDOWN.closing:
            raise CollectionClosedError("the profile is closing")
        limit = _MAIN_THREAD_TIMEOUT_SECONDS if timeout is None else timeout
        box: dict[str, Any] = {}
        done = threading.Event()

        def run() -> None:
            try:
                box["value"] = work()
            except Exception as exc:  # carried back to the requesting thread
                box["error"] = exc
            finally:
                done.set()

        anki_compat.run_on_main(run)
        waited = 0.0
        while not done.wait(min(_CLOSING_POLL_SECONDS, max(0.0, limit - waited))):
            waited += _CLOSING_POLL_SECONDS
            if SHUTDOWN.closing:
                raise CollectionClosedError("the profile is closing")
            if waited >= limit:
                raise TimeoutError("Anki's main thread did not answer in time")
        if "error" in box:
            raise box["error"]
        value: _T = box["value"]
        return value

    # --- Anki glue: everything below touches the collection ------------------------------------
    def read(self, note_id: int, timeout: Optional[float] = None) -> NoteSnapshot:
        """Read the note on the Qt main thread and flatten it for use off that thread.

        Raises:
            CollectionClosedError: The collection is gone (see :meth:`on_main`).
            TimeoutError: The main thread did not answer within ``timeout`` seconds (default
                :data:`_MAIN_THREAD_TIMEOUT_SECONDS`).
        """

        def read() -> NoteSnapshot:
            if _collection_gone():
                raise CollectionClosedError("the collection is closed")
            note = anki_compat.get_note(note_id)
            return NoteSnapshot(
                note_id=note_id,
                note_type=note_type_name(note),
                fields=note_fields(note),
                deck_ids=anki_compat.note_deck_ids(note),
                marks=NoteMarks.read(note),
            )

        return self.on_main(read, timeout)

    def write_back(
        self,
        snapshot: NoteSnapshot,
        results: list[tuple[SmartNotesFieldRule, GenerationResult]],
        materialize: Callable[[Any, GenerationResult], str],
        writer: GeneratedNoteWriter,
        status: GenerationStatus,
        *,
        unchanged_since: Optional[Mapping[str, str]] = None,
        status_alone: bool = True,
    ) -> tuple[dict[str, str], set[str]]:
        """Write every generated result into the note, with the run's generation status.

        Re-reads the note rather than reusing the snapshot: generation took as long as the
        providers took, and the user may have edited the note meanwhile. A field that has gone
        missing since is left out of the returned map, which the caller turns into an error for
        that field alone. One field that cannot be materialized never discards its siblings.

        Args:
            snapshot: The note as the run read it (its id, and the marks that say whether
                recording ``status`` would change anything).
            results: What the run generated, one entry per target field.
            materialize: Turns a result into the field's text (media written once).
            writer: Puts the results and ``status`` onto the note.
            status: The run's verdict (tags, opt-in status field) — recorded in the SAME update.
            unchanged_since: The field values the run started from, to compare-and-set
                against. A target whose current value differs was changed by somebody while
                it was being generated, and is KEPT rather than overwritten. ``None`` (the
                clipper's regenerate) writes unconditionally, as it always has.
            status_alone: Whether a run that wrote no content may still write the note just to
                record ``status``.

        Returns:
            ``(written, kept)``: ``{field: text}`` for what stuck (unmarked — the REPORTED value
            is what the clipper shows a human), and the names kept because they changed under
            the run.
        """
        status_due = status_alone and writer.recorder.needs_write(
            status, snapshot.marks, attempted=True
        )
        if not results and not status_due:
            return {}, set()

        def write() -> tuple[dict[str, str], set[str]]:
            note = anki_compat.get_note(snapshot.note_id)
            applied = writer.apply(
                note,
                snapshot.note_id,
                results,
                materialize,
                status,
                unchanged_since=unchanged_since,
            )
            if applied.written or (applied.marked and status_alone):
                anki_compat.update_note(note)
                ReplacedMedia.trash(applied.superseded)
            return applied.written, applied.kept

        return self.on_main(write)


def _collection_gone() -> bool:
    """Whether Anki's main window has no collection open (main thread)."""
    window = anki_compat.main_window()
    return window is not None and getattr(window, "col", None) is None
