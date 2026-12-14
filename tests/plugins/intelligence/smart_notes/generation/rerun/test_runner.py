"""The chunk loop: a job saved as it goes, resumed after a restart, ended by Stop."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from omnia.core.system import anki_compat
from omnia.core.system.concurrency.progress import JobTracker
from omnia.plugins.intelligence.smart_notes.config import (
    SmartNotesFieldConfig,
    SmartNotesNoteTypeConfig,
    SmartNotesSettings,
)
from omnia.plugins.intelligence.smart_notes.generation.rerun import (
    CHUNK_SIZE,
    RerunJob,
    RerunJobRunner,
    RerunJobStore,
)

_SETTINGS = SmartNotesSettings(
    note_types=[
        SmartNotesNoteTypeConfig(
            note_type="Vocab",
            base_field="Word",
            fields=[SmartNotesFieldConfig(field="Synonyms")],
        )
    ]
)


@pytest.fixture(autouse=True)
def quiet(monkeypatch):
    shown: list[str] = []
    monkeypatch.setattr(
        anki_compat, "show_tooltip", lambda text, period_ms=None: shown.append(text)
    )
    monkeypatch.setattr(anki_compat, "single_shot", lambda ms, callback: None)
    return shown


class _Batches:
    """Stands in for the batch: records each chunk; answers at once unless told to hold."""

    def __init__(self, hold=False):
        self.chunks: list[list[int]] = []
        self.settings: list = []
        self.hold = hold
        self.pending = None

    def __call__(self, service, settings, note_ids, on_done, surface):
        self.chunks.append(list(note_ids))
        self.settings.append(settings)
        summary = SimpleNamespace(cancelled=surface.cancelled(), message=lambda: "ok")
        if self.hold:
            self.pending = lambda: on_done(summary)
        else:
            on_done(summary)


def _runner(tmp_path, batches, tracker=None, profile="learner"):
    return RerunJobRunner(
        lambda: "service",
        lambda: _SETTINGS,
        RerunJobStore(tmp_path),
        tracker or JobTracker(),
        lambda: profile,
        run_batch=batches,
    )


class TestAJob:
    def test_runs_chunk_by_chunk_and_forgets_the_job_at_the_end(self, tmp_path, quiet):
        batches = _Batches()
        ids = list(range(1, CHUNK_SIZE + 6))
        tracker = JobTracker()

        problem = _runner(tmp_path, batches, tracker).start("Vocab", ["Synonyms"], ids)

        assert problem == ""
        assert batches.chunks == [ids[:CHUNK_SIZE], ids[CHUNK_SIZE:]]
        assert batches.settings[0].note_types[0].fields[0].overwrite is True
        assert RerunJobStore(tmp_path).load() is None
        assert not tracker.active
        assert quiet  # it says it is done

    def test_the_job_is_saved_after_each_written_chunk(self, tmp_path):
        batches = _Batches(hold=True)
        ids = list(range(1, CHUNK_SIZE * 2 + 1))
        _runner(tmp_path, batches).start("Vocab", ["Synonyms"], ids)

        assert RerunJobStore(tmp_path).load().remaining == tuple(ids)
        batches.pending()  # the first chunk is written

        assert RerunJobStore(tmp_path).load().remaining == tuple(ids[CHUNK_SIZE:])

    def test_a_second_job_is_refused_while_one_runs(self, tmp_path):
        batches = _Batches(hold=True)
        runner = _runner(tmp_path, batches)
        runner.start("Vocab", ["Synonyms"], [1])

        assert runner.start("Vocab", ["Synonyms"], [2])


class TestAResume:
    def test_picks_up_where_a_restart_left_it(self, tmp_path):
        RerunJobStore(tmp_path).save(
            RerunJob.new("learner", "Vocab", ["Synonyms"], [1, 2, 3]).without([1])
        )
        batches = _Batches()
        tracker = JobTracker()

        _runner(tmp_path, batches, tracker).resume()

        assert batches.chunks == [[2, 3]]
        assert RerunJobStore(tmp_path).load() is None

    def test_another_profiles_job_is_left_alone(self, tmp_path):
        RerunJobStore(tmp_path).save(
            RerunJob.new("someone", "Vocab", ["Synonyms"], [1])
        )
        batches = _Batches()

        _runner(tmp_path, batches).resume()

        assert batches.chunks == []

    def test_a_job_interrupted_by_teardown_is_kept_for_the_next_start(self, tmp_path):
        batches = _Batches(hold=True)
        runner = _runner(tmp_path, batches)
        ids = list(range(1, CHUNK_SIZE * 2 + 1))
        runner.start("Vocab", ["Synonyms"], ids)

        runner.teardown()
        batches.pending()

        assert len(batches.chunks) == 1
        assert RerunJobStore(tmp_path).load().remaining == tuple(ids[CHUNK_SIZE:])


class TestStop:
    def test_stop_ends_the_job_and_forgets_it(self, tmp_path):
        batches = _Batches(hold=True)
        tracker = JobTracker()
        _runner(tmp_path, batches, tracker).start(
            "Vocab", ["Synonyms"], list(range(1, CHUNK_SIZE * 2 + 1))
        )

        tracker.cancel()
        batches.pending()

        assert len(batches.chunks) == 1
        assert RerunJobStore(tmp_path).load() is None
        assert not tracker.active
