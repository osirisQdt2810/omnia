"""The jobs kept between restarts: one per profile, saved whole, read back, forgotten."""

from __future__ import annotations

import json

from omnia.plugins.intelligence.smart_notes.generation.browser import (
    GenerateJob,
    GenerateJobStore,
)
from omnia.plugins.intelligence.smart_notes.generation.browser.store import FILE_NAME


class TestTheStore:
    def test_saves_reads_and_forgets(self, tmp_path):
        store = GenerateJobStore(tmp_path / "smart_notes")
        job = GenerateJob.new("learner", ["Vocab"], ["Synonyms"], [5, 6])

        assert store.load("learner") is None
        store.save(job)
        assert store.load("learner") == job
        store.clear("learner")
        assert store.load("learner") is None
        assert not (tmp_path / "smart_notes" / FILE_NAME).exists()

    def test_a_job_in_one_profile_never_replaces_anothers(self, tmp_path):
        store = GenerateJobStore(tmp_path)
        mine = GenerateJob.new("learner", ["Vocab"], ["Synonyms"], [1, 2])
        theirs = GenerateJob.new("someone", ["Vocab"], ["Synonyms"], [3])

        store.save(mine)
        store.save(theirs)
        store.clear("someone")

        assert store.load("learner") == mine
        assert store.load("someone") is None

    def test_the_one_job_the_old_action_saved_is_its_profiles(self, tmp_path):
        (tmp_path / FILE_NAME).write_text(
            json.dumps(
                {
                    "profile": "learner",
                    "note_type": "Vocab",
                    "fields": ["Synonyms"],
                    "remaining": [4, 5],
                    "total": 5,
                }
            ),
            encoding="utf-8",
        )

        job = GenerateJobStore(tmp_path).load("learner")

        assert job is not None and job.remaining == (4, 5) and job.done == 3
        assert GenerateJobStore(tmp_path).load("someone") is None

    def test_an_unreadable_file_is_no_job(self, tmp_path):
        (tmp_path / FILE_NAME).write_text("{ not json", encoding="utf-8")

        assert GenerateJobStore(tmp_path).load("learner") is None

    def test_a_profile_named_like_a_job_key_is_still_a_profile(self, tmp_path):
        store = GenerateJobStore(tmp_path)
        job = GenerateJob.new("remaining", ["Vocab"], ["Synonyms"], [1])

        store.save(job)

        assert GenerateJobStore(tmp_path).load("remaining") == job
