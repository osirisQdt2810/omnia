"""Writing a batch's outcomes back to the notes, in slices, on the main thread (:class:`BatchWriteBack`)."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Optional

from omnia.core.components.logs import get_logger
from omnia.core.language.i18n import Text
from omnia.core.system import anki_compat
from omnia.plugins.intelligence.smart_notes.generation.batch.item import NoteOutcome
from omnia.plugins.intelligence.smart_notes.generation.batch.summary import (
    BatchSummary,
    merge_examples,
)
from omnia.plugins.intelligence.smart_notes.generation.progress import (
    ProgressSurface,
)
from omnia.plugins.intelligence.smart_notes.generation.records.note_locks import (
    GeneratedNoteWriter,
)

if TYPE_CHECKING:
    pass

logger = get_logger("smart_notes")


# How many notes are written to the collection before the main thread is handed back to Qt.
#
# Small enough that a slice is well under a frame's worth of work even with media, large enough
# that a 1500-note batch is ~60 posted closures rather than 1500. The number that matters is not
# the throughput — the writes take what they take — but whether Anki repaints and answers input
# while they happen, and anything in this range does.
_WRITE_SLICE = 25


# How often to look again when the write-back is holding off for a reviewer.
#
# Polled rather than driven by Anki's state hook, because the question is "is it safe NOW" and a
# poll cannot miss an answer: a hook unsubscribed at the wrong moment, or a state change that
# happens while a slice is mid-flight, leaves the rest of a batch unwritten with nothing to
# restart it. Two seconds is under a card's reading time, so nothing waits long after the
# reviewer is closed.
_REVIEW_RECHECK_MS = 2000


#: Write-backs that have generated content in hand and have not written all of it yet.
#:
#: Held here rather than on the generator, because what has to find them is the profile closing —
#: a moment that knows nothing about which batch is running. Deferring the write while somebody
#: reviews is a courtesy; throwing away fields that cost real provider money because they quit
#: before finishing their reviews is not a trade anyone would choose, so closing flushes them.
_PENDING_WRITES: set[Callable[[], None]] = set()


def flush_pending_writes() -> None:
    """Write every batch's outstanding notes NOW. Called when the profile is closing."""
    for flush in list(_PENDING_WRITES):
        try:
            flush()
        except Exception:  # one batch must not strand another's content
            logger.exception("smart_notes: a pending write-back could not be flushed")
    _PENDING_WRITES.clear()


@dataclass(frozen=True)
class _PreparedNote:
    """A note with this run's content in it, unsaved, and how the summary already counted it.

    The count matters because a slice that cannot be written has to put its counts BACK, and the
    notes in a slice were not all counted the same way: a note from a failed outcome is written
    (to keep whatever it managed) but counted under ``failed``, never ``processed``. Rolling the
    whole slice back out of ``processed`` therefore subtracted notes that were never added —
    one mixed slice reported ``processed=-1, failed=3`` for two notes, and the negative went
    straight into the summary the user reads.
    """

    note: Any
    #: Whether preparing this note incremented ``summary.processed``.
    counted_as_processed: bool
    #: Files this note's fields STOP referencing, to trash once its write has landed.
    superseded: tuple[str, ...] = ()


class BatchWriteBack:
    """Writes a batch's outcomes into the notes, counts them, and reports the summary.

    Main-thread work, cut into posted slices so Anki keeps painting and answering input, held
    while the learner is reviewing, and flushed whole when the profile closes
    (:func:`flush_pending_writes`). Each slice is persisted as one ``update_notes`` batch.
    """

    def __init__(self, writer: GeneratedNoteWriter) -> None:
        self._writer = writer

    def write(
        self,
        outcomes: list[NoteOutcome],
        done: Callable[[BatchSummary], None],
        progress: ProgressSurface,
    ) -> None:
        """Write every outcome back, in slices, handing the main thread back between each.

        Writing is main-thread work — ``col`` may not be touched from anywhere else — and it was
        done in ONE pass over every outcome. At the sizes this feature is for that is not a
        pause, it is a freeze: 1500 notes is 1500 backend transactions plus their media, and for
        the whole of it Anki paints nothing, answers no input, and cannot show or dismiss a
        window. A batch that ran in the background specifically so the user could keep studying
        then took the screen away at the very end, which is the one moment they had stopped
        watching for it.

        So the work is cut into slices and each is POSTED rather than called, through a QTimer.
        Qt returns to its event loop between one slice and the next, so Anki repaints and answers
        input throughout, and cards appear as they are written instead of all at once.

        ``done`` is called exactly once, on the main thread, whatever happens — the progress
        surface's refcount depends on it.
        """
        summary = BatchSummary()
        cursor = {"at": 0}
        finished = {"yes": False}

        def report(result: BatchSummary) -> None:
            """Hand the run back exactly once, however it got here."""
            if finished["yes"]:
                return
            finished["yes"] = True
            _PENDING_WRITES.discard(flush)
            done(result)

        def write_remaining() -> bool:
            """Write what is left, one slice. Returns whether there is still more."""
            chunk = outcomes[cursor["at"] : cursor["at"] + _WRITE_SLICE]
            cursor["at"] += len(chunk)
            self.apply(chunk, summary)
            return cursor["at"] < len(outcomes)

        def flush() -> None:
            """Write EVERYTHING now, regardless of the reviewer. For profile close.

            Waiting for the reviewer is a courtesy; losing generated content is not a courtesy
            anybody wants. By the time this runs the user is quitting or switching profiles, so
            there is no review left to protect — and what is in hand cost real money to make.
            """
            if finished["yes"]:
                return
            try:
                while write_remaining():
                    pass
            except Exception:
                logger.exception("smart_notes: flushing the batch on close failed")
            report(summary)

        def step() -> None:
            if finished["yes"]:
                return  # a close flushed it while this tick was in the queue
            if anki_compat.reviewing() and not progress.blocks_input():
                # HOLD. Any note write makes the reviewer redraw the card on screen — it keys
                # on "some note changed", not on which one — and the redraw rebuilds the
                # webview, throwing away a half-typed answer. Someone who started a long batch
                # so they could carry on studying would be interrupted by the very thing they
                # started. The media is already on disk; only the field updates wait, and they
                # go in the moment the reviewer is left.
                #
                # NOT when the surface is modal, or the wait deadlocks on its own dialog: it
                # ends when the reviewer is left, and an ApplicationModal window is precisely
                # why the reviewer cannot be left. `mw.state` stays "review" while the Browser
                # is open on top of it, so a foreground generate started from the Browser
                # mid-review hit this every time and stranded Anki until it was quit.
                #
                # Stop still gets out. Otherwise the escape hatch from a hold is a hold away
                # from a user who is watching nothing happen and being told to wait.
                if progress.cancelled():
                    flush()
                    return
                progress.hold(
                    Text(
                        "waiting until you finish reviewing",
                        "đang chờ bạn ôn xong",
                    )
                )
                anki_compat.single_shot(_REVIEW_RECHECK_MS, step)
                return
            progress.hold("")
            try:
                more = write_remaining()
            except Exception:
                # One bad slice must not strand the run: the counts are already in `summary`,
                # and abandoning here would leak the progress refcount with it.
                logger.exception("smart_notes: writing a slice of the batch failed")
                report(summary)
                return
            if more:
                # single_shot, NOT run_on_main. `TaskManager.run_on_main` appends to a list and
                # emits a pyqtSignal — and a signal emitted from the thread it is connected on
                # is delivered DIRECTLY, i.e. synchronously. Called from the main thread it
                # therefore runs the next slice inside this one, so the event loop is never
                # reached (Anki stays frozen for the whole write-back, which this was written
                # to prevent) and the slices nest: 8444 notes is 338 of them, and Python ran
                # out of stack before it ran out of notes. A QTimer genuinely posts.
                anki_compat.single_shot(0, step)
                return
            report(summary)

        _PENDING_WRITES.add(flush)
        step()

    def apply(
        self, outcomes: list[NoteOutcome], summary: Optional[BatchSummary] = None
    ) -> BatchSummary:
        """Write generated content back to the notes + media (main thread); count outcomes.

        Counts INTO ``summary`` when one is given, because the caller writes in slices and one
        run's totals span all of them. Without one it answers for just what it was handed, which
        is what a caller writing everything at once wants.
        """
        summary = BatchSummary() if summary is None else summary
        # Filled as the outcomes are walked and persisted ONCE at the end, because one
        # `col.update_note` per note is one backend transaction, one undo entry and one
        # `operation_did_execute` per note. At 1500 notes that is 1500 of each — the Browser,
        # the sidebar and every other add-on listening re-run 1500 times, and the user's undo
        # history becomes 1500 steps deep. `update_notes` is the same write as one batch.
        pending: list[_PreparedNote] = []
        for outcome in outcomes:
            prepared: Optional[_PreparedNote]
            if outcome.failed:
                # Write whatever it managed before it broke (usually nothing), then count it as
                # failed. It must NOT reach ``empty_note_ids``: we do not know there was nothing
                # to make here, and that list's consumer DELETES the note.
                prepared = self._prepare_note(outcome, counted_as_processed=False)
                summary.failed += 1
            elif not outcome.results:
                self._count(outcome, summary)
                # A note with only blocked/errored/unfilled fields counts as such, not skipped
                # (skipped means there was genuinely nothing to generate).
                if not outcome.attempted:
                    summary.skipped += 1
                if outcome.field_failures:
                    # Something broke, so we do NOT know there was nothing to make. Keep the
                    # note for a retry instead of offering it to the clip discarder.
                    summary.errored_note_ids.append(outcome.nid)
                else:
                    summary.empty_note_ids.append(outcome.nid)
                prepared = self._mark_status(outcome)
            else:
                self._count(outcome, summary)
                prepared = self._prepare_note(outcome, counted_as_processed=True)
                if prepared is not None and prepared.counted_as_processed:
                    summary.processed += 1
                else:
                    summary.failed += 1
            if prepared is not None:
                pending.append(prepared)
        self._persist(pending, summary)
        return summary

    @staticmethod
    def _count(outcome: NoteOutcome, summary: BatchSummary) -> None:
        """Add a (non-broken) note's field counts and examples to ``summary``."""
        summary.blocked += outcome.blocked
        merge_examples(summary.blocked_examples, outcome.blocked_examples)
        merge_examples(summary.error_examples, outcome.error_examples)
        merge_examples(summary.unfilled_examples, outcome.unfilled_examples)
        summary.field_failures += outcome.field_failures
        summary.unfilled += outcome.unfilled
        summary.tool_fallbacks += outcome.tool_fallbacks

    def _mark_status(self, outcome: NoteOutcome) -> Optional[_PreparedNote]:
        """A status-only write for a note with no content to write, or ``None``.

        The note is read ONLY when its verdict would change it — tags that disagree, or an
        opt-in status field it actually has (both known from planning) — so a note that was
        clean and stays clean costs no read and no update at all. Best-effort: a failure is
        logged and never fails the batch.
        """
        recorder = self._writer.recorder
        if not recorder.needs_write(
            outcome.status, outcome.marks, attempted=outcome.attempted
        ):
            return None
        try:
            note = anki_compat.get_note(outcome.nid)
        except Exception:
            logger.exception(
                "smart_notes: could not read note %s to record its status", outcome.nid
            )
            return None
        applied = self._writer.apply(
            note,
            outcome.nid,
            [],
            outcome.materialize,
            outcome.status,
            attempted=outcome.attempted,
        )
        return (
            _PreparedNote(note, counted_as_processed=False) if applied.marked else None
        )

    def _persist(self, prepared: list[_PreparedNote], summary: BatchSummary) -> None:
        """Write the prepared notes as ONE batch, and count them as failed if that will not.

        The counts were already moved to ``processed`` while preparing, because that is where
        "did this note get content" is known; a batch that then cannot be written moves them
        back rather than reporting a save that did not happen. Only the ones actually counted
        there — see :class:`_PreparedNote`.

        Superseded media is trashed only once the write has SUCCEEDED, for the same reason:
        media the note still references must survive a failed write.
        """
        if not prepared:
            return
        try:
            anki_compat.update_notes([p.note for p in prepared])
        except Exception:
            logger.exception("smart_notes: writing %d notes failed", len(prepared))
            summary.processed -= sum(1 for p in prepared if p.counted_as_processed)
            summary.failed += sum(1 for p in prepared if p.counted_as_processed)
            return
        superseded = list(
            dict.fromkeys(name for p in prepared for name in p.superseded)
        )
        if superseded:
            try:
                # Asked AFTER the write, and asking about EVERY note including the ones just
                # rewritten. A filename is not owned by the note that made it: a note duplicated
                # in the Browser carries the same [sound:…], and so can a second field of the
                # same note. Excluding the written notes here would re-open exactly the hole
                # `_prepare_note` closes above, from the other side.
                keep = anki_compat.media_still_referenced(superseded)
                anki_compat.trash_media_files([n for n in superseded if n not in keep])
            except Exception:  # disk space is not worth failing a written batch over
                logger.exception(
                    "smart_notes: could not trash %d superseded media file(s)",
                    len(superseded),
                )

    def _prepare_note(
        self, outcome: NoteOutcome, *, counted_as_processed: bool
    ) -> Optional[_PreparedNote]:
        """The note with this outcome's content in it, unsaved, or ``None``.

        Separate from writing so a slice can be persisted as one batch. ``None`` means there is
        nothing to save — either the note could not be read, or no rule targeted a field it has.

        The superseded filenames ride along ON the prepared note rather than being appended to a
        list the slice shares. They used to be shared, and a note dropped by a later rule raising
        left its filenames behind in that list: the note kept its old audio, the rest of the
        slice wrote, and the file the surviving note still pointed at was trashed anyway. Media a
        note still references must not depend on which of its sibling notes succeeded.

        Args:
            outcome: What was generated for this note.
            counted_as_processed: Whether the caller has counted this note under
                ``summary.processed`` — recorded so a failed write rolls back exactly that.
        """
        try:
            note = anki_compat.get_note(outcome.nid)
            # Content and the run's generation status go onto the note together, through the
            # writer every write-back path shares. `to_store` stamps the provenance mark there,
            # and the superseded filenames are worked out there, at the only moment both the
            # old and the new value are in hand. `isolate_fields=False`: one field that cannot
            # be written fails the note, which the summary then counts.
            applied = self._writer.apply(
                note,
                outcome.nid,
                outcome.results,
                outcome.materialize,
                outcome.status,
                attempted=outcome.attempted,
                isolate_fields=False,
            )
        except Exception:
            logger.exception("smart_notes: failed to fill note %s", outcome.nid)
            return None
        if applied.written:
            return _PreparedNote(note, counted_as_processed, tuple(applied.superseded))
        # No rule targeted a field the note has; still write a changed status, uncounted.
        return _PreparedNote(note, False) if applied.marked else None
