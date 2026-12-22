"""The chunk loop: a job saved as it goes, resumed after a restart, ended by Stop, kept by a close."""

from __future__ import annotations

import json
from types import SimpleNamespace

import pytest

from omnia.core.system import anki_compat
from omnia.core.system.concurrency.progress import JobTracker
from omnia.plugins.intelligence.smart_notes.config import (
    SmartNotesFieldConfig,
    SmartNotesNoteTypeConfig,
    SmartNotesSettings,
)
from omnia.plugins.intelligence.smart_notes.generation.browser import (
    CHUNK_SIZE,
    GenerateJob,
    GenerateJobRunner,
    GenerateJobStore,
)
from omnia.plugins.intelligence.smart_notes.generation.browser.store import FILE_NAME
from omnia.plugins.intelligence.smart_notes.generation.records.provenance import ALWAYS

_SETTINGS = SmartNotesSettings(
    note_types=[
        SmartNotesNoteTypeConfig(
            note_type="Vocab",
            base_field="Word",
            fields=[SmartNotesFieldConfig(field="Synonyms")],
        )
    ],
    # One worker, one note a call: a wave of one, so a chunk is the CHUNK_SIZE floor.
    max_concurrent_generations=1,
    batch_notes_per_call=1,
)


#: Stands in for the generation service: the runner only asks it for the job's planner.
_SERVICE = SimpleNamespace(batch_planner=lambda notes_per_call: "planner")


@pytest.fixture(autouse=True)
def quiet(monkeypatch):
    shown: list[str] = []
    monkeypatch.setattr(
        anki_compat, "show_tooltip", lambda text, period_ms=None: shown.append(text)
    )
    monkeypatch.setattr(anki_compat, "single_shot", lambda ms, callback: None)
    return shown


class _Batches:
    """Stands in for the batch: records each chunk; answers at once unless told to hold.

    ``hold``: nothing comes back until :meth:`release` (generation still running).
    ``hold_writes``: generation ends at once (``on_generated``), but each chunk's write waits,
    as it does while the learner reviews, until :meth:`write_next`.
    """

    def __init__(self, hold=False, failing=(), hold_writes=False, skipping=()):
        self.chunks: list[list[int]] = []
        self.settings: list = []
        self.full_settings: list = []
        self.planners: list = []
        self.hold = hold
        self.hold_writes = hold_writes
        self.pending = None
        self.writes: list = []
        self.failing = set(failing)
        self.skipping = set(skipping)

    def __call__(
        self,
        service,
        settings,
        note_ids,
        on_done,
        surface,
        *,
        on_generated,
        planner,
        full_settings,
    ):
        self.chunks.append(list(note_ids))
        self.settings.append(settings)
        self.full_settings.append(full_settings)
        self.planners.append(planner)

        # A batch decides "cancelled" when its GENERATION ends (cohorts it never started), not
        # when its write lands: a generated chunk whose write waits is not cancelled by a Stop.
        generated_cancelled = surface.cancelled() if self.hold_writes else None

        def finish():
            # Read when the chunk ENDS, as the batch does between cohorts.
            on_done(
                SimpleNamespace(
                    cancelled=(
                        surface.cancelled()
                        if generated_cancelled is None
                        else generated_cancelled
                    ),
                    message=lambda: "ok",
                    failed_note_ids=[n for n in note_ids if n in self.failing],
                    skipped=sum(1 for n in note_ids if n in self.skipping),
                )
            )

        if self.hold:
            self.pending = lambda: (on_generated(), finish())
        elif self.hold_writes:
            self.writes.append(finish)
            on_generated()
        else:
            on_generated()
            finish()

    def write_next(self):
        self.writes.pop(0)()


def _runner(tmp_path, batches, tracker=None, profile="learner"):
    return GenerateJobRunner(
        lambda: _SERVICE,
        lambda: _SETTINGS,
        GenerateJobStore(tmp_path),
        tracker or JobTracker(),
        lambda: profile,
        run_batch=batches,
    )


class TestAJob:
    def test_runs_chunk_by_chunk_and_forgets_the_job_at_the_end(self, tmp_path, quiet):
        batches = _Batches()
        ids = list(range(1, CHUNK_SIZE + 6))
        tracker = JobTracker()

        problem = _runner(tmp_path, batches, tracker).start(
            ["Vocab"], ["Synonyms"], ids
        )

        assert problem == ""
        assert batches.chunks == [ids[:CHUNK_SIZE], ids[CHUNK_SIZE:]]
        # A plain generate fills empty fields only.
        assert batches.settings[0].note_types[0].fields[0].overwrite is False
        # Each chunk is judged against the settings the job narrowed, so a note's status
        # tags are cleared only by a run that judged all of its fields.
        assert batches.full_settings == [_SETTINGS, _SETTINGS]
        assert GenerateJobStore(tmp_path).load("learner") is None
        assert not tracker.active
        assert quiet  # it says it is done

    def test_the_job_is_saved_after_each_written_chunk(self, tmp_path):
        batches = _Batches(hold=True)
        ids = list(range(1, CHUNK_SIZE * 2 + 1))
        _runner(tmp_path, batches).start(["Vocab"], ["Synonyms"], ids)

        assert GenerateJobStore(tmp_path).load("learner").remaining == tuple(ids)
        batches.pending()  # the first chunk is written

        assert GenerateJobStore(tmp_path).load("learner").remaining == tuple(
            ids[CHUNK_SIZE:]
        )

    def test_a_second_job_is_refused_while_one_runs(self, tmp_path):
        batches = _Batches(hold=True)
        runner = _runner(tmp_path, batches)
        runner.start(["Vocab"], ["Synonyms"], [1])

        assert runner.start(["Vocab"], ["Synonyms"], [2])


class TestAResume:
    def test_picks_up_where_a_restart_left_it(self, tmp_path):
        GenerateJobStore(tmp_path).save(
            GenerateJob.new("learner", ["Vocab"], ["Synonyms"], [1, 2, 3]).without([1])
        )
        batches = _Batches()
        tracker = JobTracker()

        _runner(tmp_path, batches, tracker).resume()

        assert batches.chunks == [[2, 3]]
        assert GenerateJobStore(tmp_path).load("learner") is None

    def test_another_profiles_job_is_left_alone(self, tmp_path):
        GenerateJobStore(tmp_path).save(
            GenerateJob.new("someone", ["Vocab"], ["Synonyms"], [1])
        )
        batches = _Batches()

        _runner(tmp_path, batches).resume()

        assert batches.chunks == []

    def test_a_job_started_in_this_profile_keeps_another_profiles_job(self, tmp_path):
        theirs = GenerateJob.new("someone", ["Vocab"], ["Synonyms"], [1, 2])
        GenerateJobStore(tmp_path).save(theirs)

        _runner(tmp_path, _Batches()).start(["Vocab"], ["Synonyms"], [7, 8])

        assert GenerateJobStore(tmp_path).load("someone") == theirs

    def test_a_close_stops_the_chunk_and_keeps_the_job_for_the_next_start(
        self, tmp_path
    ):
        batches = _Batches(hold=True)
        tracker = JobTracker()
        runner = _runner(tmp_path, batches, tracker)
        ids = list(range(1, CHUNK_SIZE * 2 + 1))
        runner.start(["Vocab"], ["Synonyms"], ids, ALWAYS)

        runner.teardown()  # profile close: the batch is asked to stop between cohorts
        assert tracker.cancelled
        batches.pending()

        # A close is not Stop: the job stays, and the next start repeats this chunk at most.
        assert len(batches.chunks) == 1
        kept = GenerateJobStore(tmp_path).load("learner")
        assert kept is not None and kept.remaining == tuple(ids)
        assert kept.overwrite == ALWAYS
        assert not tracker.active

    def test_a_job_the_old_regenerate_saved_goes_on_where_it_stopped(self, tmp_path):
        # Written exactly as the old "Regenerate fields…" wrote it, under the same name.
        ids = list(range(1, CHUNK_SIZE + 31))
        (tmp_path / FILE_NAME).write_text(
            json.dumps(
                {
                    "profile": "learner",
                    "note_type": "Vocab",
                    "fields": ["Synonyms"],
                    "remaining": ids[20:],
                    "total": len(ids),
                }
            ),
            encoding="utf-8",
        )
        batches = _Batches(hold=True)
        tracker = JobTracker()

        _runner(tmp_path, batches, tracker).resume()

        # It starts from the first note not yet done, counted from where it got to...
        assert batches.chunks == [ids[20 : 20 + CHUNK_SIZE]]
        assert tracker.snapshot().done == 20
        # ...remaking the picked field as it did before.
        assert batches.settings[0].note_types[0].fields[0].overwrite is True
        batches.pending()

        assert batches.chunks[1] == ids[20 + CHUNK_SIZE :]
        assert GenerateJobStore(tmp_path).load("learner").remaining == tuple(
            ids[20 + CHUNK_SIZE :]
        )
        batches.pending()

        assert GenerateJobStore(tmp_path).load("learner") is None
        assert not tracker.active


class TestStop:
    def test_what_failed_before_the_stop_is_still_reported(self, tmp_path, quiet):
        batches = _Batches(hold=True, failing={2})
        tracker = JobTracker()
        _runner(tmp_path, batches, tracker).start(
            ["Vocab"], ["Synonyms"], list(range(1, CHUNK_SIZE * 2 + 1))
        )

        tracker.cancel()
        batches.pending()

        assert quiet[-1].endswith("· 1 failed")
        assert quiet[-1].startswith("Omnia · Generate Smart Fields: stopped")

    def test_stop_ends_the_job_and_forgets_it(self, tmp_path):
        batches = _Batches(hold=True)
        tracker = JobTracker()
        _runner(tmp_path, batches, tracker).start(
            ["Vocab"], ["Synonyms"], list(range(1, CHUNK_SIZE * 2 + 1))
        )

        tracker.cancel()
        batches.pending()

        assert len(batches.chunks) == 1
        assert GenerateJobStore(tmp_path).load("learner") is None
        assert not tracker.active


class TestTheCounts:
    def test_failures_are_kept_with_the_job_shown_and_logged_once_at_the_end(
        self, tmp_path, quiet, caplog
    ):
        ids = list(range(1, CHUNK_SIZE + 11))
        batches = _Batches(hold=True, failing={3, CHUNK_SIZE + 2})
        runner = _runner(tmp_path, batches)
        runner.start(["Vocab"], ["Synonyms"], ids)
        batches.pending()  # the first chunk: note 3 failed

        assert GenerateJobStore(tmp_path).load("learner").failed == (3,)
        with caplog.at_level("WARNING"):
            batches.pending()  # the second: one more failed, and the job ends

        assert quiet[0] == (
            "Omnia · Generate Smart Fields: running in background · 0 / 60 notes"
        )
        assert quiet[-1] == (
            "Omnia · Generate Smart Fields: done · 58 generated · 2 failed"
        )
        logged = [
            r.getMessage() for r in caplog.records if "failed; search" in r.getMessage()
        ]
        assert logged == [
            f"smart_notes: 2 note(s) failed; search the Browser for them: nid:3,{CHUNK_SIZE + 2}"
        ]

    def test_skipped_notes_are_not_counted_as_generated(self, tmp_path, quiet):
        ids = list(range(1, 11))
        batches = _Batches(failing={1}, skipping={2, 3})

        _runner(tmp_path, batches).start(["Vocab"], ["Synonyms"], ids)

        assert quiet[-1] == (
            "Omnia · Generate Smart Fields: done · 7 generated · 1 failed · 2 skipped"
        )

    def test_the_chunk_size_can_be_set(self, tmp_path):
        batches = _Batches()
        runner = GenerateJobRunner(
            lambda: _SERVICE,
            lambda: _SETTINGS,
            GenerateJobStore(tmp_path),
            JobTracker(),
            lambda: "learner",
            run_batch=batches,
            chunk_size=2,
        )

        runner.start(["Vocab"], ["Synonyms"], [1, 2, 3, 4, 5])

        assert batches.chunks == [[1, 2], [3, 4], [5]]


class TestTheChunkSize:
    def test_is_two_waves_of_the_settings_and_never_below_the_floor(self, monkeypatch):

        monkeypatch.setenv("OMNIA_SMART_NOTES_BATCHING", "10")
        wide = SmartNotesSettings(
            max_concurrent_generations=16, batch_notes_per_call=10
        )

        assert GenerateJobRunner.chunk_size_for(wide) == 2 * 16 * 10
        assert GenerateJobRunner.chunk_size_for(_SETTINGS) == CHUNK_SIZE

    def test_a_job_runs_in_chunks_of_that_size(self, tmp_path, monkeypatch):

        monkeypatch.setenv("OMNIA_SMART_NOTES_BATCHING", "10")
        wide = _SETTINGS.copy(
            update={"max_concurrent_generations": 4, "batch_notes_per_call": 10}
        )
        batches = _Batches()
        ids = list(range(1, 100))
        runner = GenerateJobRunner(
            lambda: _SERVICE,
            lambda: wide,
            GenerateJobStore(tmp_path),
            JobTracker(),
            lambda: "learner",
            run_batch=batches,
        )

        runner.start(["Vocab"], ["Synonyms"], ids)

        assert batches.chunks == [ids[:80], ids[80:]]
        assert GenerateJobStore(tmp_path).load("learner") is None


class _Clock:
    def __init__(self) -> None:
        self.now = 0.0

    def __call__(self) -> float:
        self.now += 600  # ten minutes between any two reads: never throttled
        return self.now


def _piped(tmp_path, batches, *, reviewing=True, size=10, shown=None, service=_SERVICE):
    from omnia.core.system.concurrency.notifier import ProgressNotifier

    return GenerateJobRunner(
        lambda: service,
        lambda: _SETTINGS,
        GenerateJobStore(tmp_path),
        JobTracker(),
        lambda: "learner",
        run_batch=batches,
        notifier=ProgressNotifier(
            "Generate Smart Fields",
            show=(shown if shown is not None else []).append,
            clock=_Clock(),
        ),
        chunk_size=size,
        reviewing=lambda: reviewing,
    )


class TestThePipeline:
    """Generation goes on while the writes wait for the learner to leave the reviewer."""

    def test_the_next_chunks_generate_while_a_write_is_held(self, tmp_path):
        batches = _Batches(hold_writes=True)
        ids = list(range(1, 31))

        _piped(tmp_path, batches).start(["Vocab"], ["Synonyms"], ids)

        assert batches.chunks == [ids[:10], ids[10:20], ids[20:]]
        # Nothing is written yet, so nothing is crossed off: a crash loses no note.
        assert GenerateJobStore(tmp_path).load("learner").remaining == tuple(ids)
        assert len(batches.writes) == 3

    def test_leaving_the_reviewer_writes_the_queue_in_order_and_ends_the_job(
        self, tmp_path
    ):
        batches = _Batches(hold_writes=True)
        ids = list(range(1, 31))
        tracker = JobTracker()
        runner = _piped(tmp_path, batches)
        runner._tracker = tracker
        runner.start(["Vocab"], ["Synonyms"], ids)

        batches.write_next()
        assert GenerateJobStore(tmp_path).load("learner").remaining == tuple(ids[10:])
        batches.write_next()
        assert GenerateJobStore(tmp_path).load("learner").remaining == tuple(ids[20:])
        batches.write_next()

        assert GenerateJobStore(tmp_path).load("learner") is None
        assert not tracker.active

    def test_the_queue_is_bounded(self, tmp_path, monkeypatch):
        from omnia.plugins.intelligence.smart_notes.generation.browser import runner

        monkeypatch.setattr(runner, "MAX_QUEUED_NOTES", 20)
        batches = _Batches(hold_writes=True)
        ids = list(range(1, 51))

        _piped(tmp_path, batches).start(["Vocab"], ["Synonyms"], ids)

        assert (
            len(batches.chunks) == 2
        )  # 20 notes wait for their write: generation waits
        batches.write_next()
        assert len(batches.chunks) == 3  # one chunk written: room for the next

    def test_a_close_writes_the_queue_and_keeps_what_was_not_generated(self, tmp_path):
        batches = _Batches(hold_writes=True)
        ids = list(range(1, 31))
        runner = _piped(tmp_path, batches, size=10)
        with_bound = list(ids)
        from omnia.plugins.intelligence.smart_notes.generation.browser import (
            runner as module,
        )

        old, module.MAX_QUEUED_NOTES = module.MAX_QUEUED_NOTES, 20
        try:
            runner.start(["Vocab"], ["Synonyms"], with_bound)
            runner.teardown()
            # flush_pending_writes on profile close: every held write goes in.
            while batches.writes:
                batches.write_next()
        finally:
            module.MAX_QUEUED_NOTES = old

        kept = GenerateJobStore(tmp_path).load("learner")
        assert kept is not None and kept.remaining == tuple(ids[20:])
        assert len(batches.chunks) == 2  # nothing new started on the way out

    def test_after_a_crash_the_unwritten_chunks_run_again_and_none_is_lost(
        self, tmp_path
    ):
        ids = list(range(1, 31))
        first = _Batches(hold_writes=True)
        _piped(tmp_path, first).start(["Vocab"], ["Synonyms"], ids)
        first.write_next()  # one chunk written, two generated but never written: a crash

        again = _Batches()
        _piped(tmp_path, again).resume()

        assert again.chunks == [ids[10:20], ids[20:]]
        assert GenerateJobStore(tmp_path).load("learner") is None

    def test_one_planner_serves_the_whole_job(self, tmp_path):
        batches = _Batches(hold_writes=True)
        made: list[object] = []
        # A new planner each call: a planner built per chunk would show as three objects.
        service = SimpleNamespace(
            batch_planner=lambda notes_per_call: made.append(object()) or made[-1]
        )

        _piped(tmp_path, batches, service=service).start(
            ["Vocab"], ["Synonyms"], list(range(1, 31))
        )

        assert len(made) == 1
        assert batches.planners == [made[0]] * 3

    def test_no_chunk_takes_the_queue_past_its_bound(self, tmp_path, monkeypatch):
        from omnia.plugins.intelligence.smart_notes.generation.browser import runner

        monkeypatch.setattr(runner, "MAX_QUEUED_NOTES", 25)
        batches = _Batches(hold_writes=True)

        _piped(tmp_path, batches, size=10).start(
            ["Vocab"], ["Synonyms"], list(range(1, 51))
        )

        # 10 + 10 queued leaves room for 5, not another 10.
        assert [len(chunk) for chunk in batches.chunks] == [10, 10, 5]

    def test_chunks_that_end_at_once_do_not_grow_the_stack(self, tmp_path):
        # Every chunk ends inside its own call, as one with nothing to make does.
        batches = _Batches()
        ids = list(range(1, 5001))

        _piped(tmp_path, batches, size=1).start(["Vocab"], ["Synonyms"], ids)

        assert len(batches.chunks) == 5000
        assert GenerateJobStore(tmp_path).load("learner") is None

    def test_the_notice_says_processed_and_written_while_writes_wait(self, tmp_path):
        shown: list[str] = []
        batches = _Batches(hold_writes=True)
        ids = list(range(1, 301))

        _piped(tmp_path, batches, size=100, shown=shown).start(
            ["Vocab"], ["Synonyms"], ids
        )

        assert any(
            line.startswith(
                "Omnia · Generate Smart Fields: 300 / 300 processed · 0 written"
            )
            and "(writes wait until you leave review)" in line
            for line in shown
        ), shown
