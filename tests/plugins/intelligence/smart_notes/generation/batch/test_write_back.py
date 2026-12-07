"""Tests for the batch write-back: slices on the main thread, the reviewer wait, rollback and status tags."""

from __future__ import annotations

import contextlib

from omnia.plugins.intelligence.smart_notes.config import (
    SmartNotesSettings,
)
from omnia.plugins.intelligence.smart_notes.generation.batch import (
    BatchGenerator,
)
from omnia.plugins.intelligence.smart_notes.generation.batch.write_back import (
    _PreparedNote,
)
from tests.plugins.intelligence.smart_notes.generation.batch.fakes import (
    CannedService,
    FakeCompat,
    FakeNote,
    bare_generator,
    generator_for,
    note_type_config,
    outcome_of,
    patch_compat,
)


class TestWritingBackDoesNotHogTheMainThread:
    """Writing is main-thread work, and it used to be done in ONE pass over every outcome.

    At the sizes this feature exists for that is not a pause, it is a freeze: 1500 notes is 1500
    backend transactions plus their media, and for the whole of it Anki paints nothing and
    answers no input. A batch that ran in the background so the user could keep studying then
    took the screen away at the very end — the one moment they had stopped watching for it.
    """

    def _settings(self, **kw) -> SmartNotesSettings:
        base = {"note_types": [note_type_config()], "regenerate_when_batching": False}
        base.update(kw)
        return SmartNotesSettings(**base)

    def _many(self, monkeypatch, count: int, slice_size: int):
        from omnia.plugins.intelligence.smart_notes.generation import (
            batch as batch_module,
        )

        monkeypatch.setattr(batch_module.write_back, "_WRITE_SLICE", slice_size)
        notes = {
            nid: FakeNote(nid, "Basic", {"Word": f"w{nid}", "Def": ""})
            for nid in range(1, count + 1)
        }
        fake = FakeCompat(notes)
        patch_compat(monkeypatch, fake)
        return fake, list(notes)

    def test_each_slice_waits_for_the_event_loop(self, monkeypatch):
        """The slices must be POSTED, not called — and the difference is not academic.

        `TaskManager.run_on_main` appends to a list and emits a pyqtSignal, and a signal emitted
        on the thread it is connected to is delivered DIRECTLY. Called from the main thread it
        therefore ran the next slice inside the current one: the event loop was never reached,
        so Anki stayed frozen for the whole write-back, and the slices nested until Python ran
        out of stack. 8444 notes is 338 slices and a RecursionError.

        Counting calls could not tell those apart — a recursive hand-off calls just as often.
        What distinguishes them is that the work is still WAITING when `run` returns.
        """
        from omnia.plugins.intelligence.smart_notes.generation.progress import Silent

        fake, nids = self._many(monkeypatch, 60, 10)
        settings = self._settings()

        BatchGenerator(generator_for(settings), settings).run(
            nids, lambda _s: None, surface=Silent()
        )

        assert len(fake.updated) == 10, "it wrote past the first slice without yielding"
        assert fake.pending_timers, "the next slice was never posted"

        ticks = fake.drain_timers()

        assert fake.updated == nids
        assert (
            ticks == 5
        ), f"60 notes in tens is five ticks after the first slice, got {ticks}"

    def test_every_note_is_still_written(self, monkeypatch):
        # Slicing must not drop the tail, which is the obvious way to get this wrong.
        fake, nids = self._many(monkeypatch, 57, 10)
        settings = self._settings()

        BatchGenerator(generator_for(settings), settings).run(nids, lambda _s: None)
        fake.drain_timers()

        assert fake.updated == nids

    def test_the_counts_span_every_slice(self, monkeypatch):
        # One summary for the run, not one per slice.
        _fake, nids = self._many(monkeypatch, 57, 10)
        settings = self._settings()
        summaries: list = []

        BatchGenerator(generator_for(settings), settings).run(nids, summaries.append)
        _fake.drain_timers()

        assert (
            len(summaries) == 1
        ), "the caller was told the batch finished more than once"
        assert summaries[0].processed == 57

    def test_a_slice_is_one_write_not_one_per_note(self, monkeypatch):
        """One `col.update_note` per note is one backend transaction, one undo entry and one
        `operation_did_execute` PER NOTE.

        At 1500 notes that is 1500 of each: the Browser, the sidebar and every other add-on
        listening re-run 1500 times, and the user's undo history becomes 1500 steps deep. The
        same content written as a batch is one of each per slice.
        """
        from omnia.plugins.intelligence.smart_notes.generation.progress import Silent

        _fake, nids = self._many(monkeypatch, 40, 10)
        settings = self._settings()
        batches: list[int] = []
        import omnia.plugins.intelligence.smart_notes.generation.batch as batch_module

        monkeypatch.setattr(
            batch_module.write_back.anki_compat,
            "update_notes",
            lambda notes, col=None: batches.append(len(notes)),
        )

        BatchGenerator(generator_for(settings), settings).run(
            nids, lambda _s: None, surface=Silent()
        )
        _fake.drain_timers()

        assert batches == [10, 10, 10, 10], batches

    def test_a_batch_that_cannot_be_written_is_counted_as_failed(self, monkeypatch):
        # Not as processed. Reporting a save that did not happen is how a user goes looking for
        # cards that are not there.
        from omnia.plugins.intelligence.smart_notes.generation.progress import Silent

        _fake, nids = self._many(monkeypatch, 20, 10)
        settings = self._settings()
        import omnia.plugins.intelligence.smart_notes.generation.batch as batch_module

        def refuse(notes, col=None):
            raise RuntimeError("collection is locked")

        monkeypatch.setattr(batch_module.write_back.anki_compat, "update_notes", refuse)
        summaries: list = []

        BatchGenerator(generator_for(settings), settings).run(
            nids, summaries.append, surface=Silent()
        )
        _fake.drain_timers()

        assert summaries[0].processed == 0
        assert summaries[0].failed == 20

    def test_the_progress_surface_is_finished_exactly_once(self, monkeypatch):
        # It is a refcount on Anki's GLOBAL progress manager: finishing twice, or never,
        # breaks every add-on's dialogs for the rest of the session.
        from omnia.plugins.intelligence.smart_notes.generation.progress import (
            ProgressSurface,
        )

        class Counter(ProgressSurface):
            finishes = 0

            def finish(self):
                Counter.finishes += 1

        _fake, nids = self._many(monkeypatch, 40, 10)
        settings = self._settings()

        BatchGenerator(generator_for(settings), settings).run(
            nids, lambda _s: None, surface=Counter()
        )
        _fake.drain_timers()

        assert Counter.finishes == 1

    def test_a_slice_that_explodes_still_ends_the_run(self, monkeypatch):
        # Abandoning mid-chain would strand the caller AND leak the progress refcount.
        _fake, nids = self._many(monkeypatch, 40, 10)
        settings = self._settings()
        gen = BatchGenerator(generator_for(settings), settings)
        calls = {"n": 0}
        real = gen._writes.apply

        def boom(outcomes, summary=None):
            calls["n"] += 1
            if calls["n"] == 2:
                raise RuntimeError("disk on fire")
            return real(outcomes, summary)

        monkeypatch.setattr(gen._writes, "apply", boom)
        summaries: list = []

        gen.run(nids, summaries.append)
        _fake.drain_timers()

        assert len(summaries) == 1, "the run never reported back"


class TestWritingWaitsForTheReviewer:
    """Generating in the background is pointless if it interrupts the studying it was for.

    Any note write at all makes the reviewer redraw the card on screen: `Reviewer.op_executed`
    keys on `changes.note_text` with no check of WHICH note changed, and `_redraw_current_card`
    re-runs `_showQuestion`, which rebuilds the webview — including the type-in box. So a batch
    writing 1500 notes while someone studies flickers their card about sixty times and throws
    away any answer they were part-way through typing.

    The media is on disk either way; only the field updates wait.

    Every test here runs on a NON-blocking surface, because that is the only surface the wait
    makes sense on — see ``TestAModalRunNeverWaitsForTheReviewer``.
    """

    def _settings(self, **kw) -> SmartNotesSettings:
        base = {"note_types": [note_type_config()], "regenerate_when_batching": False}
        base.update(kw)
        return SmartNotesSettings(**base)

    def _surface(self):
        from omnia.plugins.intelligence.smart_notes.generation.progress import Silent

        return Silent()

    def _running(self, monkeypatch, count=4, reviewing=True):
        notes = {
            nid: FakeNote(nid, "Basic", {"Word": f"w{nid}", "Def": ""})
            for nid in range(1, count + 1)
        }
        fake = FakeCompat(notes)
        fake.in_review = reviewing
        patch_compat(monkeypatch, fake)
        return fake, list(notes)

    def test_nothing_is_written_while_a_card_is_on_screen(self, monkeypatch):
        fake, nids = self._running(monkeypatch)
        settings = self._settings()

        BatchGenerator(generator_for(settings), settings).run(
            nids, lambda _s: None, surface=self._surface()
        )

        assert fake.updated == [], "it rewrote notes under someone who was studying"
        assert fake.pending_timers, "it gave up instead of waiting"

    def test_it_writes_as_soon_as_the_reviewer_is_left(self, monkeypatch):
        fake, nids = self._running(monkeypatch)
        settings = self._settings()
        summaries: list = []
        BatchGenerator(generator_for(settings), settings).run(
            nids, summaries.append, surface=self._surface()
        )
        assert fake.updated == []

        fake.in_review = False
        fake.fire_timers()

        assert fake.updated == nids
        assert len(summaries) == 1, "the run never reported back"

    def test_it_keeps_waiting_for_as_long_as_the_reviewer_is_open(self, monkeypatch):
        # Re-arms rather than giving up after one look: a review session is many minutes.
        fake, nids = self._running(monkeypatch)
        settings = self._settings()
        BatchGenerator(generator_for(settings), settings).run(
            nids, lambda _s: None, surface=self._surface()
        )

        for _ in range(5):
            fake.fire_timers()

        assert fake.updated == []
        assert fake.pending_timers, "it stopped watching and the batch would never land"

    def test_a_batch_started_outside_review_writes_straight_away(self, monkeypatch):
        # The ordinary case must not pay a two-second wait for a reviewer that is not there.
        fake, nids = self._running(monkeypatch, reviewing=False)
        settings = self._settings()

        BatchGenerator(generator_for(settings), settings).run(
            nids, lambda _s: None, surface=self._surface()
        )

        assert fake.updated == nids
        assert fake.pending_timers == []

    def test_review_started_mid_write_stops_the_remaining_slices(self, monkeypatch):
        """The check is per slice, not once at the start.

        Someone can open the reviewer while a batch is already writing, and the slices still to
        come must notice — otherwise the first card they see is redrawn under them.
        """
        from omnia.plugins.intelligence.smart_notes.generation import (
            batch as batch_module,
        )

        monkeypatch.setattr(batch_module.write_back, "_WRITE_SLICE", 2)
        fake, nids = self._running(monkeypatch, count=6, reviewing=False)
        settings = self._settings()
        gen = BatchGenerator(generator_for(settings), settings)
        real = gen._writes.apply

        def start_reviewing(outcomes, summary=None):
            result = real(outcomes, summary)
            fake.in_review = True  # they open the reviewer after the first slice lands
            return result

        monkeypatch.setattr(gen._writes, "apply", start_reviewing)

        gen.run(nids, lambda _s: None, surface=self._surface())

        assert fake.updated == nids[:2], fake.updated
        assert fake.pending_timers, "the rest of the batch wrote over an open reviewer"


class TestAFailedWriteRollsBackOnlyWhatItCounted:
    """A slice's notes were not all counted the same way, so it cannot roll back as a block.

    A note whose generation FAILED is still written — it keeps whatever the run managed before
    it broke — but it is counted under ``failed``, never ``processed``. Subtracting the whole
    slice from ``processed`` therefore removes notes that were never added there, and a mixed
    slice that fails to write reports a NEGATIVE processed count straight into the summary the
    user reads, plus one failure per note more than there were notes.
    """

    def _settings(self, **kw) -> SmartNotesSettings:
        base = {"note_types": [note_type_config()], "regenerate_when_batching": False}
        base.update(kw)
        return SmartNotesSettings(**base)

    def _apply(self, outcomes, *, write_fails: bool):
        """Count these outcomes, with the batched write either landing or raising."""
        gen = bare_generator()
        gen._writes._prepare_note = (  # type: ignore[method-assign]
            lambda outcome, *, counted_as_processed: _PreparedNote(
                FakeNote(outcome.nid, "Basic", {}), counted_as_processed
            )
        )
        import omnia.plugins.intelligence.smart_notes.generation.batch as batch_module

        calls: list = []

        def update_notes(notes, col=None):
            calls.append(notes)
            if write_fails:
                raise RuntimeError("collection is locked")

        original = batch_module.write_back.anki_compat.update_notes
        batch_module.write_back.anki_compat.update_notes = update_notes
        try:
            return gen._writes.apply(outcomes)
        finally:
            batch_module.write_back.anki_compat.update_notes = original

    def _outcomes(self):
        return [
            # Broke mid-note, but produced something on the way — written, counted `failed`.
            outcome_of(1, failed=True, results=[("rule", "result")]),
            outcome_of(2, results=[("rule", "result")]),  # counted `processed`
        ]

    def test_a_successful_write_counts_each_note_once(self):
        summary = self._apply(self._outcomes(), write_fails=False)

        assert (summary.processed, summary.failed) == (1, 1)

    def test_a_failed_write_does_not_invent_counts(self):
        summary = self._apply(self._outcomes(), write_fails=True)

        assert (
            summary.processed == 0
        ), f"rolled back more than it added (processed={summary.processed})"
        assert summary.failed == 2, f"counted {summary.failed} failures for 2 notes"

    def test_the_count_never_goes_negative(self):
        summary = self._apply(self._outcomes(), write_fails=True)

        assert summary.processed >= 0
        assert "-" not in summary.message(), summary.message()


class TestAModalRunNeverWaitsForTheReviewer:
    """The wait is only coherent on a surface the user can act around.

    `ModalDialog` is `ApplicationModal`. Waiting for the user to leave the reviewer while that
    window is up waits forever: leaving the reviewer is exactly what the dialog prevents, and
    `finish()` is only reached once the write completes. The pair deadlocks Anki until it is
    killed, and the generated content only survives because quitting flushes it.

    `mw.state` stays "review" while the Browser is open on top of it, so the ordinary route in
    is not exotic: study, press `b`, select notes, generate with background mode off.
    """

    def _settings(self, **kw) -> SmartNotesSettings:
        base = {"note_types": [note_type_config()], "regenerate_when_batching": False}
        base.update(kw)
        return SmartNotesSettings(**base)

    def _run(self, monkeypatch, surface, count=4):
        notes = {
            nid: FakeNote(nid, "Basic", {"Word": f"w{nid}", "Def": ""})
            for nid in range(1, count + 1)
        }
        fake = FakeCompat(notes)
        fake.in_review = True
        patch_compat(monkeypatch, fake)
        settings = self._settings()
        summaries: list = []
        BatchGenerator(generator_for(settings), settings).run(
            list(notes), summaries.append, surface=surface
        )
        return fake, list(notes), summaries

    def test_the_modal_run_writes_straight_through(self, monkeypatch):
        from omnia.plugins.intelligence.smart_notes.generation.progress import (
            ModalDialog,
        )

        fake, nids, summaries = self._run(monkeypatch, ModalDialog())

        assert fake.updated == nids, "it waited behind its own modal dialog"
        assert len(summaries) == 1, "the run never reported, so the dialog never closed"

    def test_the_dialog_is_closed_rather_than_left_over_the_reviewer(self, monkeypatch):
        from omnia.plugins.intelligence.smart_notes.generation.progress import (
            ModalDialog,
        )

        fake, _nids, _summaries = self._run(monkeypatch, ModalDialog())

        assert (
            "finish" in fake.progress
        ), "Anki was left behind a dialog nothing would ever close"

    def test_a_non_modal_run_still_waits(self, monkeypatch):
        # The courtesy is not being dropped — it is being confined to where it can be honoured.
        from omnia.plugins.intelligence.smart_notes.generation.progress import Silent

        fake, _nids, _summaries = self._run(monkeypatch, Silent())

        assert fake.updated == []
        assert fake.pending_timers


class TestStopEscapesTheWaitForTheReviewer:
    """Pressing Stop during the wait has to end it, or the only way out is quitting Anki.

    The hold re-arms every two seconds for as long as the reviewer is open, and it is the one
    state where the user is watching a job that says it is waiting and doing nothing about it.
    The content is already generated and already paid for, so Stop writes it rather than
    discarding it — cancelling the WAIT, not the work.
    """

    def _settings(self, **kw) -> SmartNotesSettings:
        base = {"note_types": [note_type_config()], "regenerate_when_batching": False}
        base.update(kw)
        return SmartNotesSettings(**base)

    def _waiting(self, monkeypatch, count=4):
        from omnia.core.system.concurrency.progress import JobTracker
        from omnia.plugins.intelligence.smart_notes.generation.progress import (
            BackgroundBar,
        )

        notes = {
            nid: FakeNote(nid, "Basic", {"Word": f"w{nid}", "Def": ""})
            for nid in range(1, count + 1)
        }
        fake = FakeCompat(notes)
        fake.in_review = True
        patch_compat(monkeypatch, fake)
        settings = self._settings()
        tracker = JobTracker()
        summaries: list = []
        BatchGenerator(generator_for(settings), settings).run(
            list(notes), summaries.append, surface=BackgroundBar(tracker)
        )
        assert fake.updated == [], "the fixture did not actually wait"
        return fake, tracker, list(notes), summaries

    def test_stopping_writes_what_was_waiting(self, monkeypatch):
        fake, tracker, nids, _summaries = self._waiting(monkeypatch)

        tracker.cancel()
        fake.fire_timers()

        assert (
            fake.updated == nids
        ), "Stop threw away content that had already been paid for"

    def test_stopping_ends_the_wait(self, monkeypatch):
        fake, tracker, _nids, summaries = self._waiting(monkeypatch)

        tracker.cancel()
        fake.fire_timers()
        fake.fire_timers()

        assert len(summaries) == 1, "the run reported once, or not at all"
        assert (
            fake.pending_timers == []
        ), "it went on re-arming after being told to stop"


class TestQuittingWhileAWriteIsWaiting:
    """Deferring the write is a courtesy; losing the work is not a trade anyone would choose.

    Generated fields cost real provider money. A write-back holding off for the reviewer has
    them in hand and nowhere yet to put them, so quitting Anki — or switching the feature off —
    has to flush them first. Anki fires `profile_will_close` BEFORE it closes the collection
    (`AnkiQt.unloadProfile`), so there is still somewhere to write.
    """

    def _settings(self, **kw) -> SmartNotesSettings:
        base = {"note_types": [note_type_config()], "regenerate_when_batching": False}
        base.update(kw)
        return SmartNotesSettings(**base)

    def _waiting(self, monkeypatch, count=6):
        """A batch whose write-back is held off by an open reviewer."""
        from omnia.plugins.intelligence.smart_notes.generation import (
            batch as batch_module,
        )

        monkeypatch.setattr(batch_module.write_back, "_WRITE_SLICE", 2)
        notes = {
            nid: FakeNote(nid, "Basic", {"Word": f"w{nid}", "Def": ""})
            for nid in range(1, count + 1)
        }
        fake = FakeCompat(notes)
        fake.in_review = True
        patch_compat(monkeypatch, fake)
        settings = self._settings()
        summaries: list = []
        # Non-blocking, because a modal run does not defer at all — its dialog is the reason
        # the reviewer cannot be left, so waiting for that would never end.
        from omnia.plugins.intelligence.smart_notes.generation.progress import Silent

        BatchGenerator(generator_for(settings), settings).run(
            list(notes), summaries.append, surface=Silent()
        )
        assert fake.updated == [], "the fixture did not actually defer"
        return fake, list(notes), summaries

    def test_closing_writes_everything_that_was_waiting(self, monkeypatch):
        from omnia.plugins.intelligence.smart_notes.generation.batch import (
            flush_pending_writes,
        )

        fake, nids, _ = self._waiting(monkeypatch)

        flush_pending_writes()

        assert fake.updated == nids, "generated content was thrown away on close"

    def test_it_writes_even_though_the_reviewer_is_still_open(self, monkeypatch):
        # By the time this runs the user is quitting, so there is no review left to protect.
        from omnia.plugins.intelligence.smart_notes.generation.batch import (
            flush_pending_writes,
        )

        fake, nids, _ = self._waiting(monkeypatch)
        assert fake.in_review is True

        flush_pending_writes()

        assert fake.updated == nids

    def test_the_run_still_reports_back_exactly_once(self, monkeypatch):
        from omnia.plugins.intelligence.smart_notes.generation.batch import (
            flush_pending_writes,
        )

        _fake, _nids, summaries = self._waiting(monkeypatch)

        flush_pending_writes()

        assert len(summaries) == 1
        assert summaries[0].processed == 6

    def test_a_timer_that_fires_after_the_flush_does_nothing(self, monkeypatch):
        # The held callback is still on Anki's queue when the profile closes; running the
        # write twice would duplicate every note in the batch.
        from omnia.plugins.intelligence.smart_notes.generation.batch import (
            flush_pending_writes,
        )

        fake, nids, summaries = self._waiting(monkeypatch)
        flush_pending_writes()

        fake.in_review = False
        fake.fire_timers()

        assert fake.updated == nids, fake.updated
        assert len(summaries) == 1

    def test_a_finished_batch_leaves_nothing_registered(self, monkeypatch):
        # Otherwise every completed batch of the session is re-run at close.
        from omnia.plugins.intelligence.smart_notes.generation.batch import (
            flush_pending_writes,
        )
        from omnia.plugins.intelligence.smart_notes.generation.batch.write_back import (
            _PENDING_WRITES,
        )

        fake, nids, _ = self._waiting(monkeypatch)
        fake.in_review = False
        fake.drain_timers()  # one tick per slice, plus the one that noticed the reviewer left
        assert fake.updated == nids

        flush_pending_writes()

        assert fake.updated == nids, "a finished batch wrote itself again on close"
        assert not _PENDING_WRITES

    def test_switching_the_feature_off_flushes_too(self, monkeypatch):
        # Same reasoning, different trigger: the work is done and paid for either way.
        fake, nids, _ = self._waiting(monkeypatch)
        from omnia.plugins.intelligence.smart_notes import SmartNotesPlugin

        plugin = SmartNotesPlugin()
        with contextlib.suppress(Exception):
            # The rest of teardown needs Anki; the flush is the first thing on_disable does,
            # which is the point — it has to happen before anything can fail.
            plugin.on_disable(None)

        assert fake.updated == nids


class TestWhoseWorkARegenerationMayDestroy:
    """`Overwrite` says filled fields should be refreshed. It does not say whose work may go.

    A sentence the user typed and one Omnia generated are indistinguishable to a rule that only
    knows the field is non-empty, so `overwrite_scope` asks the second question separately.
    """

    def _settings(self, scope, **kw):
        base = {
            "note_types": [note_type_config()],
            "regenerate_when_batching": True,
            "overwrite_scope": scope,
        }
        base.update(kw)
        return SmartNotesSettings(**base)

    def _run(self, monkeypatch, scope, existing):
        notes = {1: FakeNote(1, "Basic", {"Word": "cat", "Def": existing})}
        fake = FakeCompat(notes)
        patch_compat(monkeypatch, fake)
        settings = self._settings(scope)
        BatchGenerator(generator_for(settings), settings).run([1], lambda _s: None)
        fake.drain_timers()
        return notes[1]["Def"]

    def test_by_default_a_regeneration_replaces_anything(self, monkeypatch):
        # What Overwrite already did. Changing that silently would be worse than a setting.
        from omnia.plugins.intelligence.smart_notes.generation.records.provenance import (
            ALWAYS,
        )

        after = self._run(monkeypatch, ALWAYS, "<b>written by hand</b>")

        assert "written by hand" not in after

    def test_ours_only_leaves_a_hand_written_field_alone(self, monkeypatch):
        from omnia.plugins.intelligence.smart_notes.generation.records.provenance import (
            OURS_ONLY,
        )

        after = self._run(monkeypatch, OURS_ONLY, "<b>written by hand</b>")

        assert after == "<b>written by hand</b>"

    def test_ours_only_still_refreshes_what_omnia_wrote(self, monkeypatch):
        from omnia.plugins.intelligence.smart_notes.generation.records.provenance import (
            OURS_ONLY,
            stamp,
        )

        after = self._run(monkeypatch, OURS_ONLY, stamp("an older definition"))

        assert "an older definition" not in after

    def test_ours_only_stops_once_the_user_has_edited_it(self, monkeypatch):
        """The reason the mark carries a fingerprint rather than just saying "mine".

        The comment survives typing — it is a DOM node — so a bare mark would still authorise
        destroying the edit.
        """
        from omnia.plugins.intelligence.smart_notes.generation.records.provenance import (
            OURS_ONLY,
            stamp,
        )

        edited = stamp("an older definition").replace("older", "older, improved by me")

        after = self._run(monkeypatch, OURS_ONLY, edited)

        assert "improved by me" in after

    def test_not_ours_protects_audio_already_paid_for(self, monkeypatch):
        from omnia.plugins.intelligence.smart_notes.generation.records.provenance import (
            NOT_OURS,
        )

        after = self._run(monkeypatch, NOT_OURS, "[sound:omnia-1-Def.mp3]")

        assert after == "[sound:omnia-1-Def.mp3]"

    def test_an_empty_field_is_filled_whatever_the_scope(self, monkeypatch):
        # The setting is about OVERWRITING. The most protective scope must still not stop a
        # blank field from being generated in the first place — there is nothing to protect.
        from omnia.plugins.intelligence.smart_notes.generation.records.provenance import (
            NOT_OURS,
            unstamp,
        )

        after = self._run(monkeypatch, NOT_OURS, "")

        assert unstamp(after) == "generated"

    def test_what_omnia_writes_carries_its_mark(self, monkeypatch):
        from omnia.plugins.intelligence.smart_notes.generation.records.provenance import (
            ALWAYS,
            is_untouched,
            unstamp,
        )

        after = self._run(monkeypatch, ALWAYS, "")

        assert is_untouched(after), "an unmarked write can never be recognised later"
        assert unstamp(after) == "generated", "the reader must see only the content"


class TestReadingWhichMediaAFieldIsGivingUp:
    """Pure: given a field's old HTML, which files may be trashed."""

    def _read(self, previous):
        from omnia.plugins.intelligence.smart_notes.generation.records.provenance import (
            superseded_media,
        )

        return superseded_media(previous)

    def test_a_sound_tag(self):
        assert self._read("[sound:omnia-1-Audio.mp3]") == ["omnia-1-Audio.mp3"]

    def test_an_image_tag_in_either_quote_style(self):
        assert self._read('<img src="omnia-1-Pic.png">') == ["omnia-1-Pic.png"]
        assert self._read("<img src='omnia-1-Pic.png'>") == ["omnia-1-Pic.png"]

    def test_another_addons_media_is_left_alone(self):
        """The reason the prefix exists.

        A real collection carries media from several sources — AwesomeTTS and HyperTTS write
        `googletts-…`, pasted images land as `paste-…`. Trashing those because a field happened
        to hold one would delete somebody's audio on the strength of a filename.
        """
        assert self._read("[sound:googletts-b4728f64-ee872c9f.mp3]") == []
        assert self._read('<img src="paste-abc123.jpg">') == []

    def test_ours_is_taken_and_theirs_is_kept_from_the_same_field(self):
        both = '[sound:googletts-aaa.mp3] <img src="omnia-9-Pic.png">'

        assert self._read(both) == ["omnia-9-Pic.png"]

    def test_an_empty_or_text_only_field_gives_up_nothing(self):
        assert self._read("") == []
        assert self._read(None) == []
        assert self._read("<b>just words</b>") == []

    def test_the_same_file_twice_is_listed_once(self):
        twice = "[sound:omnia-1-A.mp3] [sound:omnia-1-A.mp3]"

        assert self._read(twice) == ["omnia-1-A.mp3"]


class TestRegeneratingAFieldDoesNotLeaveTheOldFile:
    """`MediaManager.write_data` renames on collision rather than overwriting.

    So regenerating a field writes a NEW file and leaves the previous audio on disk referenced
    by nobody. Five regenerations of one field is five files and one useful one — which on a
    real collection came to hundreds of megabytes of audio nothing could play.
    """

    def _settings(self, **kw) -> SmartNotesSettings:
        base = {"note_types": [note_type_config()], "regenerate_when_batching": True}
        base.update(kw)
        return SmartNotesSettings(**base)

    def _run(self, monkeypatch, previous):
        notes = {1: FakeNote(1, "Basic", {"Word": "cat", "Def": previous})}
        fake = FakeCompat(notes)
        patch_compat(monkeypatch, fake)
        settings = self._settings()
        BatchGenerator(generator_for(settings), settings).run([1], lambda _s: None)
        return fake

    def test_the_file_the_field_stops_referencing_is_trashed(self, monkeypatch):
        fake = self._run(monkeypatch, "[sound:omnia-1-Def.mp3]")

        assert fake.trashed == ["omnia-1-Def.mp3"]

    def test_a_file_a_duplicate_note_still_plays_is_kept(self, monkeypatch):
        """*Notes → Create Copy* leaves two notes pointing at one file.

        Regenerating the original stops IT referencing the audio, but the copy still plays it.
        Trashing on the strength of "this field used to point at it" silences the copy, with
        nothing on screen to say so — the user finds out the next time that card comes up.
        """
        notes = {
            1: FakeNote(1, "Basic", {"Word": "cat", "Def": "[sound:omnia-1-Def.mp3]"})
        }
        fake = FakeCompat(notes)
        fake.still_referenced = {"omnia-1-Def.mp3"}
        patch_compat(monkeypatch, fake)
        settings = self._settings()

        BatchGenerator(generator_for(settings), settings).run([1], lambda _s: None)

        assert fake.trashed == []

    def test_an_identical_regeneration_keeps_the_file_the_note_now_points_at(
        self, monkeypatch
    ):
        """Regenerating does not always produce a NEW filename.

        Anki's ``add_data_to_folder_uniquely`` hashes before it renames: identical bytes come
        back under the name that already exists, and only a real collision gets a suffix.
        ``materialize`` asks for a deterministic name (``omnia-<nid>-<field>.<ext>``), so
        re-running a batch over unchanged text with a deterministic engine (piper offline,
        google_translate) gets the SAME name back. That name is then both the note's new
        reference and an entry in the superseded list, and trashing it silences exactly the
        notes the re-run had just regenerated — silently, recoverable only via Check Media.
        """
        from omnia.core.system import anki_compat
        from omnia.plugins.intelligence.smart_notes.config import SmartNotesFieldRule
        from omnia.plugins.intelligence.smart_notes.engine.generators import (
            GenerationResult,
        )
        from omnia.plugins.intelligence.smart_notes.generation import (
            batch as batch_module,
        )

        trashed: list = []
        note = FakeNote(1, "Basic", {"Word": "cat", "Def": "[sound:omnia-1-Def.mp3]"})
        # Anki's own behaviour: the name it was handed comes straight back.
        monkeypatch.setattr(anki_compat, "add_media_file", lambda name, data: name)
        monkeypatch.setattr(anki_compat, "get_note", lambda nid, col=None: note)
        monkeypatch.setattr(anki_compat, "update_notes", lambda notes, col=None: None)
        monkeypatch.setattr(
            anki_compat,
            "trash_media_files",
            lambda names, col=None: trashed.extend(names),
        )
        monkeypatch.setattr(
            anki_compat, "media_still_referenced", lambda names, col=None: set()
        )

        rule = SmartNotesFieldRule(target_field="Def", kind="tts")
        outcome = batch_module.item.NoteOutcome(
            1,
            materialize=batch_module.note_materializer(1),
            results=[(rule, GenerationResult("tts", data=b"same", ext="mp3"))],
        )
        settings = self._settings()
        BatchGenerator(generator_for(settings), settings)._writes.apply([outcome])

        assert (
            note["Def"] == "[sound:omnia-1-Def.mp3]"
        ), "the fixture no longer models the identical-bytes case"
        assert trashed == [], "it trashed the file the note still points at"

    def test_another_addons_file_in_that_field_is_not(self, monkeypatch):
        fake = self._run(monkeypatch, "[sound:googletts-b4728f64.mp3]")

        assert fake.trashed == []

    def test_a_field_that_held_no_media_trashes_nothing(self, monkeypatch):
        fake = self._run(monkeypatch, "")

        assert fake.trashed == []

    def test_nothing_is_trashed_when_the_write_fails(self, monkeypatch):
        """Media the note still references must survive a failed write.

        Trashing at preparation time would delete the audio a note is still pointing at, the
        moment the write behind it does not land.
        """
        import omnia.plugins.intelligence.smart_notes.generation.batch as batch_module

        def refuse(notes, col=None):
            raise RuntimeError("collection is locked")

        notes = {
            1: FakeNote(1, "Basic", {"Word": "cat", "Def": "[sound:omnia-1-Def.mp3]"})
        }
        fake = FakeCompat(notes)
        patch_compat(monkeypatch, fake)
        monkeypatch.setattr(batch_module.write_back.anki_compat, "update_notes", refuse)
        settings = self._settings()

        BatchGenerator(generator_for(settings), settings).run([1], lambda _s: None)

        assert fake.trashed == []

    def test_a_trash_that_fails_does_not_fail_the_batch(self, monkeypatch):
        # Disk space is not worth losing a written batch over.
        import omnia.plugins.intelligence.smart_notes.generation.batch as batch_module

        notes = {
            1: FakeNote(1, "Basic", {"Word": "cat", "Def": "[sound:omnia-1-Def.mp3]"})
        }
        fake = FakeCompat(notes)
        patch_compat(monkeypatch, fake)
        monkeypatch.setattr(
            batch_module.write_back.anki_compat,
            "trash_media_files",
            lambda names, col=None: (_ for _ in ()).throw(OSError("read-only")),
        )
        settings = self._settings()
        summaries: list = []

        BatchGenerator(generator_for(settings), settings).run([1], summaries.append)

        assert summaries[0].processed == 1
        assert fake.updated == [1]


class TestGenerationStatusTags:
    """Each note a batch ends is tagged with how it ended, inside the write it already makes."""

    def _run(
        self, monkeypatch, notes, *, results=(), blocked=(), failed=(), **settings_kw
    ):
        """Plan ``notes``, walk them against a canned outcome, write back; return the fake."""
        fake = FakeCompat({note.id: note for note in notes})
        patch_compat(monkeypatch, fake)
        settings = SmartNotesSettings(note_types=[note_type_config()], **settings_kw)
        gen = BatchGenerator(CannedService(results, blocked, failed), settings)
        plans, _skipped = gen._build_plans([note.id for note in notes])
        gen._writes.apply(gen._run_cohort(plans, force_overwrite=False))
        return fake

    def _note(self, nid, tags=(), **fields):
        note = FakeNote(nid, "Basic", {"Word": "cat", "Def": "", **fields})
        note.tags = list(tags)
        return note

    def _filled(self):
        from omnia.plugins.intelligence.smart_notes.config import SmartNotesFieldRule
        from omnia.plugins.intelligence.smart_notes.engine import GenerationResult

        return [
            (
                SmartNotesFieldRule(target_field="Def"),
                GenerationResult("text", text="x"),
            )
        ]

    def test_a_note_with_an_errored_field_is_tagged_failed(self, monkeypatch):
        from omnia.plugins.intelligence.smart_notes.engine import FailedField

        note = self._note(1)
        fake = self._run(
            monkeypatch, [note], failed=[FailedField("Def", "ai: HTTP 401", "error")]
        )

        assert note.tags == ["omnia::gen::failed"]
        assert fake.updated == [1]

    def test_a_note_with_a_blocked_field_is_tagged_blocked(self, monkeypatch):
        from omnia.plugins.intelligence.smart_notes.engine import BlockedField

        note = self._note(2)
        self._run(monkeypatch, [note], blocked=[BlockedField("Def", ["Word"])])

        assert note.tags == ["omnia::gen::blocked"]

    def test_an_unproductive_cloze_is_not_tagged(self, monkeypatch):
        from omnia.plugins.intelligence.smart_notes.engine import FailedField

        note = self._note(3)
        fake = self._run(
            monkeypatch,
            [note],
            failed=[FailedField("Def", "cloze: word not found", "unproductive")],
        )

        assert note.tags == []
        assert fake.updated == []

    def test_a_clean_run_removes_the_tags_in_the_same_write(self, monkeypatch):
        note = self._note(
            4, tags=["vocab", "omnia::gen::failed", "omnia::gen::blocked"]
        )
        fake = self._run(monkeypatch, [note], results=self._filled())

        assert note.tags == ["vocab"]
        assert fake.updated == [4]  # ONE update: the content and the tags together

    def test_a_skipped_note_still_loses_stale_tags(self, monkeypatch):
        note = self._note(5, tags=["omnia::gen::failed"])
        fake = self._run(monkeypatch, [note])

        assert note.tags == []
        assert fake.updated == [5]

    def test_no_churn_when_the_tags_already_match(self, monkeypatch):
        from omnia.plugins.intelligence.smart_notes.engine import FailedField

        failed_before = self._note(6, tags=["omnia::gen::failed"])
        clean_before = self._note(7)
        fake = self._run(
            monkeypatch,
            [failed_before],
            failed=[FailedField("Def", "ai: HTTP 401", "error")],
        )
        fake_clean = self._run(monkeypatch, [clean_before])

        assert failed_before.tags == ["omnia::gen::failed"]
        assert fake.updated == []
        assert fake_clean.updated == []

    def test_the_status_field_rides_the_content_write(self, monkeypatch):
        from omnia.plugins.intelligence.smart_notes.generation.records.gen_status import (
            STATUS_FIELD,
        )

        note = self._note(8, **{STATUS_FIELD: ""})
        fake = self._run(
            monkeypatch, [note], results=self._filled(), gen_status_field=True
        )

        assert note[STATUS_FIELD].startswith("ok · ")
        assert fake.updated == [8]

    def test_the_status_field_option_off_writes_nothing_extra(self, monkeypatch):
        from omnia.plugins.intelligence.smart_notes.generation.records.gen_status import (
            STATUS_FIELD,
        )

        note = self._note(9, **{STATUS_FIELD: ""})
        self._run(monkeypatch, [note], results=self._filled())

        assert note[STATUS_FIELD] == ""

    def test_a_note_without_the_status_field_is_not_written_for_it(self, monkeypatch):
        from omnia.plugins.intelligence.smart_notes.engine import FailedField

        # Attempted (a field declined) with the option on: the note is read for its status
        # field, has none, and so is left unwritten.
        note = self._note(10)
        fake = self._run(
            monkeypatch,
            [note],
            failed=[FailedField("Def", "cloze: word not found", "unproductive")],
            gen_status_field=True,
        )

        assert fake.updated == []


class TestGenerationStatusOnTheEdges:
    """What the status recording does when a note, the recording or the write breaks."""

    def _settings(self):
        return SmartNotesSettings(note_types=[note_type_config()])

    def _note(self, nid, tags=()):
        note = FakeNote(nid, "Basic", {"Word": "cat", "Def": ""})
        note.tags = list(tags)
        return note

    def test_a_broken_note_is_tagged_failed_with_its_blocked_tag_untouched(
        self, monkeypatch
    ):
        note = self._note(1, tags=["omnia::gen::blocked"])
        fake = FakeCompat({1: note})
        patch_compat(monkeypatch, fake)

        class _Unplannable(CannedService):
            def make_run(self, config, fields, **kwargs):
                raise RuntimeError("cyclic config")

        gen = BatchGenerator(_Unplannable(), self._settings())
        plans, _ = gen._build_plans([1])
        summary = gen._writes.apply(gen._run_cohort(plans, force_overwrite=False))

        assert summary.failed == 1
        assert sorted(note.tags) == ["omnia::gen::blocked", "omnia::gen::failed"]
        assert fake.updated == [1]

    def test_a_status_that_cannot_be_recorded_still_writes_the_content(
        self, monkeypatch
    ):
        from omnia.plugins.intelligence.smart_notes.config import SmartNotesFieldRule
        from omnia.plugins.intelligence.smart_notes.engine import GenerationResult
        from omnia.plugins.intelligence.smart_notes.generation.records.gen_status import (
            StatusRecorder,
        )

        def refuse(*_a, **_k):
            raise RuntimeError("tags are read-only today")

        monkeypatch.setattr(StatusRecorder, "apply", refuse)
        note = self._note(2)
        fake = FakeCompat({2: note})
        patch_compat(monkeypatch, fake)
        results = [
            (
                SmartNotesFieldRule(target_field="Def"),
                GenerationResult("text", text="x"),
            )
        ]

        gen = BatchGenerator(CannedService(results), self._settings())
        plans, _ = gen._build_plans([2])
        summary = gen._writes.apply(gen._run_cohort(plans, force_overwrite=False))

        assert summary.processed == 1
        assert fake.updated == [2]
        assert "x" in note["Def"]

    def test_a_failed_write_counts_only_the_notes_with_content(self, monkeypatch):
        import omnia.plugins.intelligence.smart_notes.generation.batch as batch_module

        def refuse(notes, col=None):
            raise RuntimeError("collection is locked")

        status_only = outcome_of(
            3, blocked=1
        )  # nothing generated; only its tag changes
        with_content = outcome_of(4, results=[("rule", "result")])
        notes = {3: self._note(3), 4: self._note(4)}
        fake = FakeCompat(notes)
        patch_compat(monkeypatch, fake)
        monkeypatch.setattr(batch_module.write_back.anki_compat, "update_notes", refuse)
        gen = bare_generator()
        monkeypatch.setattr(
            gen._writes,
            "_prepare_note",
            lambda outcome, *, counted_as_processed: _PreparedNote(
                notes[outcome.nid], counted_as_processed
            ),
        )

        summary = gen._writes.apply([status_only, with_content])

        assert (summary.processed, summary.failed, summary.blocked) == (0, 1, 1)
