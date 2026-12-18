"""The cue form: the answer's letters hinted, in the template's style."""

from __future__ import annotations

from omnia.plugins.reviewing.word_mastery.quiz import AnswerText, HintMaker, HintStyle
from omnia.plugins.reviewing.word_mastery.stages.forms import CueForm, FormRequest

_FORM = CueForm(HintMaker())


class TestTheHint:
    def test_in_the_templates_style(self):
        request = FormRequest("1:1", AnswerText("give up"), HintStyle.FIRST_LAST.value)
        question = _FORM.ask(request)
        assert question.hint is HintStyle.FIRST_LAST and question.cue == "g _ _ e   u p"

    def test_only_the_first_spelling_is_hinted(self):
        request = FormRequest("1:1", AnswerText("colour; color"), "first_last")
        assert _FORM.ask(request).cue == "c _ _ _ _ r"

    def test_an_answer_too_short_is_no_cue(self):
        assert _FORM.ask(FormRequest("1:1", AnswerText("up"), "random")) is None
