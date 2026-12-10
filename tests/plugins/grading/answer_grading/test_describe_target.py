"""What Answer Grading tells the Assistant about a note type: which templates it grades."""

from __future__ import annotations

from omnia.core.plugin import FeatureTarget
from omnia.plugins.grading.answer_grading import AnswerGradingPlugin


class TestANoteType:
    def test_it_names_the_templates_that_ask_to_type(self):
        target = FeatureTarget(
            note_type="Picture", typing_templates=("Spell", "Đánh vần")
        )

        line = AnswerGradingPlugin().describe_target(None, target)

        assert line.startswith(
            "the Typing section grades the cards of the templates that ask to type the "
            'answer: "Spell", "Đánh vần"; '
        )
        assert "graded by the Choice section" in line

    def test_a_note_type_without_a_typing_box_is_never_graded(self):
        line = AnswerGradingPlugin().describe_target(
            None, FeatureTarget(note_type="Basic")
        )

        assert "grades none of its cards" in line and "{{type:}}" in line
        assert "graded by the Choice section" in line

    def test_a_deck_gets_nothing(self):
        assert (
            AnswerGradingPlugin().describe_target(None, FeatureTarget(deck_id=1)) == ""
        )
