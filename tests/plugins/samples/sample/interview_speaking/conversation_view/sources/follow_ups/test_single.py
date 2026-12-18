"""A conversation written on one note: its own step, then each question its FollowUps lists."""

from __future__ import annotations

from omnia.plugins.samples.sample.interview_speaking.conversation_view.sources import (
    FollowUpsSource,
)
from omnia.plugins.samples.sample.interview_speaking.conversation_view.spec import (
    ThreadSpec,
)

_SOURCE = FollowUpsSource()


def _note(**fields: str):
    return ThreadSpec().read(4, ["topic::x"], {"Prompt": "Main?", **fields})


class TestFollowUpsSource:
    def test_it_owns_a_note_listing_follow_ups_and_gathers_nothing(self):
        note = _note(FollowUps="Why?")
        assert _SOURCE.owns(note) and _SOURCE.thread(note) is None
        assert not _SOURCE.owns(_note())

    def test_its_own_step_then_one_unanswered_step_per_listed_question(self):
        note = _note(
            Answer="Because.", KeyPhrases="k", FollowUps="Why? || main? || How?"
        )

        steps = _SOURCE.conversation(note, [note]).steps

        assert [s.questions for s in steps] == [("Main?",), ("Why?",), ("How?",)]
        assert [a.text for a in steps[0].answers] == ["Because."]
        assert steps[0].note_ids == (4,) and steps[0].key_phrases == ("k",)
        assert [s.answered for s in steps[1:]] == [False, False]
