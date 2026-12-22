"""What the answer panel asks, from the card's plan of this showing (pure)."""

from __future__ import annotations

import json
from dataclasses import replace

import pytest

from omnia.plugins.reviewing.word_mastery.overlay.builder import (
    PANEL_CHOICE,
    PANEL_HINT,
    OverlayBuilder,
)
from omnia.plugins.reviewing.word_mastery.quiz import HintStyle, ScopedPool
from omnia.plugins.reviewing.word_mastery.stages.forms import AnswerForm, FormTicks
from omnia.plugins.reviewing.word_mastery.stages.plan import ShowPlan
from omnia.plugins.reviewing.word_mastery.stages.template_spec import (
    TemplateSpec,
)
from tests.plugins.reviewing.word_mastery.stages.plan_fakes import level_one_plan

_BUILDER = OverlayBuilder()
_POOL = ScopedPool(
    (answer, "", "")
    for answer in ("give up", "give in", "give out", "give away", "take up")
)


def _plan(form, fields=None, *, hint=None, **spec) -> ShowPlan:
    values = {"answer_field": "Phrasal", **spec}
    fields = fields or {"Phrasal": "give up"}
    return level_one_plan(TemplateSpec("Typed", **values), fields, form, hint=hint)


def _build(plan, *, pool=_POOL, typed_box=True):
    return _BUILDER.build(plan, pool=pool, typed_box=typed_box)


class TestChoice:
    def test_four_options_and_the_box_hidden_when_there_is_one(self):
        question = _build(_plan(AnswerForm.CHOICE))
        payload = question.payload()
        assert question.panel == PANEL_CHOICE and question.reports_score
        assert len(payload["options"]) == 4 and "give up" in payload["options"]
        assert payload["options"][payload["correct"]] == "give up"
        assert payload["hide_type_box"] is True
        assert _build(_plan(AnswerForm.CHOICE), typed_box=False).hide_type_box is False

    def test_written_options_first(self):
        fields = {"Phrasal": "give up", "Options": "give in || give out || give away"}
        question = _build(
            _plan(AnswerForm.CHOICE, fields, choices_field="Options"), pool=None
        )
        assert set(question.options) == {"give up", "give in", "give out", "give away"}

    def test_too_few_wrong_options_ask_a_cue(self):
        question = _build(_plan(AnswerForm.CHOICE), pool=None)
        assert question.kind is AnswerForm.CUE and question.panel == PANEL_HINT
        assert question.hint is not None

    def test_the_options_are_seeded(self):
        assert (
            _build(_plan(AnswerForm.CHOICE)).options
            == _build(_plan(AnswerForm.CHOICE)).options
        )


class TestCue:
    def test_the_hint_is_drawn_in_the_templates_style(self):
        question = _build(_plan(AnswerForm.CUE, cue_style=HintStyle.FIRST_LAST.value))
        assert question.panel == PANEL_HINT and not question.reports_score
        assert question.cue == "g _ _ e   u p"

    def test_a_short_answer_gets_no_panel(self):
        assert _build(_plan(AnswerForm.CUE, {"Phrasal": "up"})) is None

    def test_a_sentence_answer_gets_its_hint_too(self):
        # No spoken mode (and no key phrases) any more: a sentence is hinted like a word.
        fields = {"Answer": "We rolled back the release."}
        plan = _plan(
            AnswerForm.CUE, fields, answer_field="Answer", cue_style="first_last"
        )
        question = _build(plan)
        assert question.panel == PANEL_HINT and question.cue
        assert "rolled" not in question.cue


_SETS = ScopedPool(
    (phrases, "", "")
    for phrases in (
        "by and large · on the whole",
        "at the end of the day · all in all",
        "as a rule · more often than not",
    )
)


class TestAnAnswerOfItems:
    """A field listing items (``a || b``, an HTML list): one answer, its items apart."""

    @pytest.mark.parametrize(
        "phrases",
        ["pay off || in the long run", "<ul><li>pay off</li><li>in the long run</ul>"],
    )
    def test_no_form_shows_the_fields_separators(self, phrases):
        fields = {"KeyPhrases": phrases}
        spec = {"answer_field": "KeyPhrases", "cue_style": "first_last"}
        choice = _build(_plan(AnswerForm.CHOICE, fields, **spec), pool=_SETS)
        payload = choice.payload()
        assert payload["options"][payload["correct"]] == "pay off · in the long run"
        assert payload["answer"] == "pay off · in the long run"
        assert all(" · " in option for option in payload["options"])
        cue = _build(_plan(AnswerForm.CUE, fields, **spec)).payload()["cue"]
        assert cue == "p _ y   o _ f   ·   i n   t _ e   l _ _ g   r _ n"
        for drawn in (payload, {"cue": cue}):
            assert "|" not in json.dumps(drawn) and "<" not in json.dumps(drawn)


class TestType:
    def test_the_type_form_has_no_panel_whatever_was_stored(self):
        assert _build(_plan(AnswerForm.TYPE)) is None
        # An older Omnia's "say" is read and ignored.
        spec = TemplateSpec.of(
            "Typed", {"answer_field": "Phrasal", "answer_mode": "say"}
        )
        assert (
            _build(level_one_plan(spec, {"Phrasal": "give up"}, AnswerForm.TYPE))
            is None
        )


class TestNothingToAsk:
    def test_a_self_asking_card_or_an_empty_answer(self):
        assert _build(ShowPlan(7, 2, TemplateSpec("t"), None)) is None
        assert _build(_plan(AnswerForm.CHOICE, {"Phrasal": ""})) is None


class TestTheTicks:
    def test_an_unticked_form_moves_to_the_next_harder_one(self):
        no_choice = FormTicks(choice=False)
        question = _build(_plan(AnswerForm.CHOICE, forms=no_choice))
        assert question.kind is AnswerForm.CUE

    def test_a_choice_short_of_options_moves_to_typing_when_the_cue_is_off(self):
        no_cue = FormTicks(cue=False)
        assert _build(_plan(AnswerForm.CHOICE, forms=no_cue), pool=None) is None

    def test_no_form_ticked_draws_nothing(self):
        none = FormTicks(False, False, False)
        assert _build(_plan(AnswerForm.CHOICE, forms=none)) is None


class TestTheScript:
    def test_render_js_carries_the_payload(self):
        js = _build(_plan(AnswerForm.CHOICE)).render_js()
        prefix = "window.omniaOverlay && window.omniaOverlay.render("
        assert js.startswith(prefix)
        payload = json.loads(js[len(prefix) : -2])
        assert payload["panel"] == "choice" and payload["card_id"] == 7


class TestAPreviewsPanel:
    def test_it_says_it_is_a_preview(self):
        question = _build(_plan(AnswerForm.CHOICE))
        assert question.payload()["preview"] is False
        assert replace(question, preview=True).payload()["preview"] is True
