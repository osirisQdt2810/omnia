"""The cue form: the answer's letters hinted, in the template's style."""

from __future__ import annotations

import pytest

from omnia.plugins.reviewing.memory_stage.quiz import AnswerText, HintMaker, HintStyle
from omnia.plugins.reviewing.memory_stage.stages.forms import CueForm, FormRequest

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


class TestAnAnswerOfItems:
    @pytest.mark.parametrize(
        "field",
        [
            "pay off || in the long run",
            "<ul><li>pay off</li><li>in the long run</li></ul>",
        ],
    )
    def test_each_item_is_hinted_and_the_items_kept_apart(self, field):
        request = FormRequest("1:1", AnswerText.of_field(field), "first_last")
        cue = _FORM.ask(request).cue
        assert cue == "p _ y   o _ f   ·   i n   t _ e   l _ _ g   r _ n"
        assert "|" not in cue

    def test_every_style_keeps_the_items_apart(self):
        answer = AnswerText.of_field("as a matter of fact || on the edge of town")
        for style in HintStyle:
            cue = _FORM.ask(FormRequest("1:2", answer, style.value)).cue
            assert cue.count("   ·   ") == 1 and "|" not in cue
