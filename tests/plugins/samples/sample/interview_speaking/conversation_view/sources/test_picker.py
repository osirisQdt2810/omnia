"""Which source writes the card's conversation: a thread first, then a note's own list."""

from __future__ import annotations

from omnia.plugins.samples.sample.interview_speaking.conversation_view.sources import (
    FollowUpsSource,
    SourcePicker,
    ThreadNotesSource,
)
from omnia.plugins.samples.sample.interview_speaking.conversation_view.spec import (
    ThreadSpec,
)


def _note(tags, **fields):
    return ThreadSpec().read(1, tags, fields)


class TestSourcePicker:
    def test_a_thread_wins_over_a_list(self):
        note = _note(["thread::a"], FollowUps="Why?")
        assert isinstance(SourcePicker().for_note(note), ThreadNotesSource)

    def test_a_list_alone_is_the_follow_ups_source(self):
        assert isinstance(
            SourcePicker().for_note(_note([], FollowUps="Why?")), FollowUpsSource
        )

    def test_a_note_with_neither_has_no_conversation(self):
        assert SourcePicker().for_note(_note(["topic::x"])) is None
