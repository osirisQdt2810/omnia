"""A conversation's steps and answers as value objects."""

from __future__ import annotations

from omnia.plugins.samples.sample.interview_speaking.conversation_view.transcript import (
    Answer,
    Conversation,
    Step,
)


class TestSteps:
    def test_a_step_knows_its_parts_and_notes(self):
        step = Step(("Q",), (Answer("x", 1, 2), Answer("y", 3)), (1, 3))
        assert step.answered and step.parts == (2,) and step.holds(3)
        assert not Step(("Q",)).answered

    def test_a_conversation_without_one_notes_step(self):
        first, second = Step(("a",), note_ids=(1,)), Step(("b",), note_ids=(2,))
        assert Conversation((first, second)).without(1).steps == (second,)
