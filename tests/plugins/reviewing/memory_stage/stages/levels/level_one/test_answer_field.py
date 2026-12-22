"""Level 1: the card's own answer, in the form its memory calls for."""

from __future__ import annotations

import pytest

from omnia.plugins.reviewing.memory_stage.stages.forms import AnswerForm, FormPolicy
from omnia.plugins.reviewing.memory_stage.stages.levels import LevelOne, RoundRequest
from omnia.plugins.reviewing.memory_stage.stages.template_spec import TemplateSpec
from tests.plugins.reviewing.memory_stage.stages.memory_fakes import memory_at

_FIELDS = {
    "Word": "<b>resilient</b>",
    "Options": "recover || rally || revive",
    "Topic": "Health",
}


def _request(spec: TemplateSpec, stability: float = 3, recall: float = 0.9):
    return RoundRequest(1, 0, spec, memory_at(stability, recall), _FIELDS, FormPolicy())


class TestTheRound:
    def test_the_answer_field_as_plain_text_and_the_form_by_memory(self):
        spec = TemplateSpec(
            "mean2word",
            answer_field="Word",
            choices_field="Options",
            group_field="Topic",
        )
        round_ = LevelOne().round(_request(spec))
        assert round_.level == 1 and round_.answer.shown == "resilient"
        assert round_.wanted is AnswerForm.CUE and round_.answer_field == "Word"
        assert round_.written == ("recover", "rally", "revive")
        assert round_.group == "Health" and not round_.target
        assert LevelOne().round(_request(spec, 30, 0.95)).wanted is AnswerForm.TYPE

    def test_a_self_asking_template_has_no_round(self):
        assert LevelOne().round(_request(TemplateSpec("wordweb"))) is None

    def test_the_box_accepts_the_answer_alone(self):
        round_ = LevelOne().round(_request(TemplateSpec("t", answer_field="Word")))
        assert round_.accepted(AnswerForm.TYPE) == ("resilient",)

    @pytest.mark.parametrize(
        "phrases",
        ["pay off || in the long run", "<ul><li>pay off</li><li>in the long run</ul>"],
    )
    def test_an_answer_field_listing_items_is_one_answer_of_them(self, phrases):
        spec = TemplateSpec("Ask", answer_field="KeyPhrases")
        fields = {"KeyPhrases": phrases}
        request = RoundRequest(1, 0, spec, memory_at(3, 0.9), fields, FormPolicy())
        answer = LevelOne().round(request).answer
        assert answer.items == ("pay off", "in the long run")
        assert answer.shown == "pay off · in the long run"
