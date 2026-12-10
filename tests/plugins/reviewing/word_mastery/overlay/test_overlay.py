"""What the answer panel asks, from the card's plan of this showing (pure)."""

from __future__ import annotations

import json
from dataclasses import replace

from omnia.plugins.reviewing.word_mastery.overlay.builder import (
    PANEL_CHOICE,
    PANEL_HINT,
    OverlayBuilder,
)
from omnia.plugins.reviewing.word_mastery.quiz import HintStyle, ScopedPool
from omnia.plugins.reviewing.word_mastery.stages.forms import AnswerForm, ShowPlan
from omnia.plugins.reviewing.word_mastery.stages.template_spec import (
    TemplateSpec,
)

_BUILDER = OverlayBuilder()
_POOL = ScopedPool(
    (answer, "", "")
    for answer in ("give up", "give in", "give out", "give away", "take up")
)


def _plan(form, *, hint=None, **spec) -> ShowPlan:
    values = {"answer_field": "Phrasal", **spec}
    return ShowPlan(7, 2, TemplateSpec("Typed", **values), form, hint=hint)


def _build(plan, fields=None, *, pool=_POOL, typed_box=True):
    return _BUILDER.build(
        plan, fields or {"Phrasal": "give up"}, pool=pool, typed_box=typed_box
    )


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
            _plan(AnswerForm.CHOICE, choices_field="Options"), fields, pool=None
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
    def test_the_hint_is_drawn_in_the_plans_style(self):
        question = _build(_plan(AnswerForm.CUE, hint=HintStyle.FIRST_LAST))
        assert question.panel == PANEL_HINT and not question.reports_score
        assert question.cue == "g _ _ e   u p"

    def test_a_short_answer_gets_no_panel(self):
        assert _build(_plan(AnswerForm.CUE, hint=None), {"Phrasal": "up"}) is None

    def test_a_sentence_answer_gets_its_hint_too(self):
        # No spoken mode (and no key phrases) any more: a sentence is hinted like a word.
        fields = {"Answer": "We rolled back the release."}
        plan = _plan(AnswerForm.CUE, hint=HintStyle.FIRST_LAST, answer_field="Answer")
        question = _build(plan, fields)
        assert question.panel == PANEL_HINT and question.cue
        assert "rolled" not in question.cue


class TestType:
    def test_the_type_form_has_no_panel_whatever_was_stored(self):
        assert _build(_plan(AnswerForm.TYPE)) is None
        # An older Omnia's "say" is read and ignored.
        spec = TemplateSpec.of(
            "Typed", {"answer_field": "Phrasal", "answer_mode": "say"}
        )
        assert _build(ShowPlan(7, 2, spec, AnswerForm.TYPE)) is None


class TestNothingToAsk:
    def test_a_self_asking_card_or_an_empty_answer(self):
        assert _build(ShowPlan(7, 2, TemplateSpec("t"), None)) is None
        assert _build(_plan(AnswerForm.CHOICE), {"Phrasal": ""}) is None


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
