"""The first of a showing's forms that can be asked is the one asked (FormAsker)."""

from __future__ import annotations

from omnia.plugins.reviewing.memory_stage.asking.forms import (
    AnswerForm,
    FormAsker,
    FormRequest,
)
from omnia.plugins.reviewing.memory_stage.quiz import AnswerText, ScopedPool

_POOL = ScopedPool((a, "", "") for a in ("recover", "rebound", "rally", "revive"))


def _request(answer: str = "resilient", **values) -> FormRequest:
    return FormRequest(
        seed="1:2", answer=AnswerText(answer), cue_style="random", **values
    )


class TestTheOrderIsWalked:
    def test_the_first_form_that_can_be_asked(self):
        asker = FormAsker()
        order = (AnswerForm.CHOICE, AnswerForm.CUE, AnswerForm.TYPE)
        assert asker.ask(order, _request(pool=_POOL)).form is AnswerForm.CHOICE
        # Too few wrong options: the next form.
        assert asker.ask(order, _request()).form is AnswerForm.CUE
        # Too short for a hint as well: typing.
        assert asker.ask(order, _request("up")).form is AnswerForm.TYPE

    def test_nothing_can_be_asked(self):
        asker = FormAsker()
        assert asker.ask((AnswerForm.CHOICE,), _request()) is None
        assert asker.ask((), _request()) is None

    def test_each_form_has_its_implementation(self):
        asker = FormAsker()
        for form in AnswerForm:
            assert asker.form(form).form is form
