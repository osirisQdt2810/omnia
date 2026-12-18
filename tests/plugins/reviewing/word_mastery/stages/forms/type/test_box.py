"""The type form: the box alone asks, so it can always be asked."""

from __future__ import annotations

from omnia.plugins.reviewing.word_mastery.quiz import AnswerText, HintMaker
from omnia.plugins.reviewing.word_mastery.stages.forms import (
    AnswerForm,
    FormRequest,
    TypeForm,
)


class TestTyping:
    def test_always_asked(self):
        question = TypeForm(HintMaker()).ask(
            FormRequest("1", AnswerText("up"), "random")
        )
        assert question.form is AnswerForm.TYPE and not question.options
