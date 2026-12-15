"""The job kept between restarts: saved whole, read back, forgotten."""

from __future__ import annotations

from omnia.plugins.intelligence.smart_notes.generation.browser import (
    GenerateJob,
    GenerateJobStore,
)


class TestTheStore:
    def test_saves_reads_and_forgets(self, tmp_path):
        store = GenerateJobStore(tmp_path / "smart_notes")
        job = GenerateJob.new("learner", ["Vocab"], ["Synonyms"], [5, 6])

        assert store.load() is None
        store.save(job)
        assert store.load() == job
        store.clear()
        assert store.load() is None

    def test_an_unreadable_file_is_no_job(self, tmp_path):
        (tmp_path / "rerun-job.json").write_text("{ not json", encoding="utf-8")

        assert GenerateJobStore(tmp_path).load() is None
