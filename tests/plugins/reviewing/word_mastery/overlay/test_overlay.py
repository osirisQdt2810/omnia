"""What the answer panel asks, from the card's plan of this showing (pure)."""

from __future__ import annotations

import json

from omnia.plugins.reviewing.word_mastery.overlay.builder import (
    PANEL_CHOICE,
    PANEL_HINT,
    PANEL_SAY,
    OverlayBuilder,
)
from omnia.plugins.reviewing.word_mastery.quiz import HintStyle, ScopedPool
from omnia.plugins.reviewing.word_mastery.stages.forms import AnswerForm, ShowPlan
from omnia.plugins.reviewing.word_mastery.stages.template_spec import (
    SwapPair,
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

    def test_a_spoken_cue_hides_the_key_phrases_in_a_plain_hint(self):
        fields = {
            "Answer": "We rolled back the release and found the root cause.",
            "Phrases": "rolled back || root cause",
        }
        plan = _plan(
            AnswerForm.CUE,
            hint=HintStyle.FIRST_LAST,
            answer_field="Answer",
            answer_mode="say",
            cue_phrases_field="Phrases",
        )
        question = _build(plan, fields)
        # ADR-094: no self-mark; a hint asks, and nothing waits on the panel.
        assert question.panel == PANEL_HINT and not question.reports_score
        assert question.phrases == ("rolled back", "root cause")
        assert "rolled" not in question.cue and "r _ _ _ _ d" in question.cue
        payload = question.payload()
        assert "phrases" not in payload and payload["cue"] == question.cue


class TestType:
    def test_typed_has_no_panel_and_spoken_is_asked_to_say_it(self):
        assert _build(_plan(AnswerForm.TYPE)) is None
        spoken = _build(_plan(AnswerForm.TYPE, answer_mode="say"))
        assert spoken.panel == PANEL_SAY and not spoken.reports_score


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


class TestPreview:
    SPEC = TemplateSpec(
        "mean2word",
        answer_field="Word",
        front_swaps=(
            SwapPair("Definition", "Example"),
            SwapPair("Definition", "Example 2"),
            SwapPair("Definition", "Empty"),
        ),
        cue_style="first_last",
    )
    FIELDS = {
        "Word": "resilient",
        "Definition": "able to recover",
        "Example": "She was resilient after the loss.",
        "Example 2": "A resilient city.",
        "Empty": "",
    }

    def test_every_form(self):
        pool = ScopedPool(
            (w, "", "") for w in ("resilient", "reside", "resist", "recover", "result")
        )
        out = _BUILDER.preview(self.SPEC, self.FIELDS, "preview:0", pool)

        assert out["asks"] and out["answer"] == "resilient"
        assert out["choice"]["panel"] == "choice" and len(out["choice"]["options"]) == 4
        assert out["cue"]["cue"] == "r _ _ _ _ _ _ _ t"
        assert out["type"] is None  # the card's own box asks
        # The front itself, swapped or not, is rendered by the page's glue.
        assert "swap" not in out

    def test_a_spoken_answers_type_form_asks_to_say_it(self):
        spoken = TemplateSpec("mean2word", answer_field="Word", answer_mode="say")

        out = _BUILDER.preview(spoken, self.FIELDS, "preview:0")

        assert out["type"]["panel"] == "say"

    def test_a_template_that_asks_nothing(self):
        assert _BUILDER.preview(TemplateSpec("word2mean"), self.FIELDS, "s") == {
            "asks": False
        }
