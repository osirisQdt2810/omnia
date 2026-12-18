"""A note's progress, a step's from its notes', and what the panel draws of it."""

from __future__ import annotations

from omnia.plugins.samples.sample.interview_speaking.conversation_view.transcript import (
    LEARNING,
    NEW,
    SECURE,
    NoteProgress,
    Topic,
)


class TestNoteProgress:
    def test_a_step_is_as_far_as_its_least_advanced_note(self):
        a = NoteProgress(SECURE, recall=0.95, topics=(Topic("t", "t"),))
        b = NoteProgress(LEARNING, recall=0.8, locked=True, waits_for=(("t", 2),))

        merged = NoteProgress.of_step([1, 2], {1: a, 2: b})

        assert (merged.state, merged.recall, merged.locked) == (LEARNING, 0.8, True)
        assert merged.waits_for == (("t", 2),) and merged.topics == (Topic("t", "t"),)

    def test_a_note_not_read_counts_as_new(self):
        assert NoteProgress.of_step([7], {}).state == NEW
        assert NoteProgress.merged([]) == NoteProgress()

    def test_unreached_is_new_or_locked(self):
        assert NoteProgress().unreached
        assert NoteProgress(LEARNING, locked=True).unreached
        assert not NoteProgress(LEARNING).unreached

    def test_the_payload_says_why_a_locked_step_waits(self):
        payload = NoteProgress(locked=True, waits_for=(("dns", 4),)).payload()

        assert payload["reason"] == (
            "Opens when its topics are learned: dns (4 more cards secure)."
        )
        assert payload["word"] == "new" and payload["recall"] is None
        assert NoteProgress(LEARNING).payload()["reason"] == ""
