"""The type form: the box alone asks, so it can always be asked."""

from __future__ import annotations

from omnia.plugins.reviewing.memory_stage.asking.forms import (
    AnswerForm,
    FormRequest,
    TypeForm,
)
from omnia.plugins.reviewing.memory_stage.quiz import AnswerText, HintMaker


class TestTyping:
    def test_always_asked(self):
        question = TypeForm(HintMaker()).ask(
            FormRequest("1", AnswerText("up"), "random")
        )
        assert question.form is AnswerForm.TYPE and not question.options
