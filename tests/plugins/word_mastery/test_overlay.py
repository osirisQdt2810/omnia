"""The answer overlay's decisions: settings, what is asked per format, and its payload."""

from __future__ import annotations

import json
import re

import pytest

from omnia.plugins.word_mastery.logic import (
    NoteTypeRoles,
    RecallFormat,
    SupportedFormats,
)
from omnia.plugins.word_mastery.overlay import (
    CLEAR_JS,
    FLIP_DELAY_MS,
    OVERLAY_CSS,
    OVERLAY_LIB_JS,
    REMOVE_JS,
    OverlayBuilder,
    OverlaySpec,
)

_SPEC = OverlaySpec(answer_field="Phrasal", cue_field="Meaning (vi)")
_FIELDS = {"Phrasal": "give up", "Meaning (vi)": "từ bỏ", "Choices": ""}
_POOL = ["give in", "give out", "give away", "take up", "look after"]
_ROLES = NoteTypeRoles.of(
    core=["Meaning → Phrasal", "Example"],
    relation=["Other particles"],
    truth=["Meaning → Phrasal"],
)

CHOICE, CUED, PRODUCE = RecallFormat.CHOICE, RecallFormat.CUED, RecallFormat.PRODUCE


def _build(fmt, spec=_SPEC, fields=None, **kwargs):
    kwargs.setdefault("card_id", 11)
    kwargs.setdefault("seed", "11:0")
    kwargs.setdefault("pool", _POOL)
    return OverlayBuilder().build(spec, fmt, fields or _FIELDS, **kwargs)


class TestOverlaySpec:
    def test_absent_keys_mean_no_overlay(self):
        spec = OverlaySpec.of({"enabled": True, "core_templates": ["A"]})
        assert spec == OverlaySpec()
        assert not spec.active

    def test_an_answer_field_switches_it_on_unless_switched_off(self):
        assert OverlaySpec.of({"answer_field": "Word"}).active
        assert not OverlaySpec.of({"answer_field": "Word", "overlay": False}).active
        assert not OverlaySpec.of({"overlay": True}).active

    def test_unreadable_values_read_as_defaults(self):
        spec = OverlaySpec.of(
            {
                "answer_field": 3,
                "cue_field": None,
                "overlay": "yes",
                "overlay_templates": {"A": "on", "B": False},
            }
        )
        assert spec == OverlaySpec(templates={"B": False})
        assert OverlaySpec.of("not a table") == OverlaySpec()

    def test_core_and_truth_card_types_by_default(self):
        assert _SPEC.applies_to("Meaning → Phrasal", _ROLES)
        assert _SPEC.applies_to("Example", _ROLES)
        assert not _SPEC.applies_to("Other particles", _ROLES)
        assert not _SPEC.applies_to("Listening", _ROLES)

    def test_a_card_type_switch_overrides_the_default(self):
        spec = OverlaySpec(
            answer_field="Phrasal",
            templates={"Example": False, "Other particles": True},
        )
        assert not spec.applies_to("Example", _ROLES)
        assert spec.applies_to("Other particles", _ROLES)

    def test_nothing_applies_while_inactive(self):
        spec = OverlaySpec(templates={"Example": True})
        assert not spec.applies_to("Example", _ROLES)

    def test_fields_lists_each_named_field_once(self):
        spec = OverlaySpec(answer_field="A", cue_field="A", choices_field="C")
        assert spec.fields() == ["A", "C"]


class TestChoice:
    def test_the_answer_and_three_distractors_in_a_stable_order(self):
        first = _build(CHOICE)
        assert first is not None and first.kind is CHOICE
        assert sorted(first.options) == ["give away", "give in", "give out", "give up"]
        assert _build(CHOICE).options == first.options
        assert first.reports_score

    def test_written_options_come_first(self):
        spec = OverlaySpec(answer_field="Phrasal", choices_field="Choices")
        fields = {**_FIELDS, "Choices": "take up || look after || Give Up || set off"}
        question = _build(CHOICE, spec, fields)
        assert sorted(question.options) == [
            "give up",
            "look after",
            "set off",
            "take up",
        ]

    def test_too_few_written_options_are_topped_up_from_the_pool(self):
        spec = OverlaySpec(answer_field="Phrasal", choices_field="Choices")
        fields = {**_FIELDS, "Choices": "set off"}
        question = _build(CHOICE, spec, fields)
        assert "set off" in question.options and len(question.options) == 4

    def test_fewer_than_three_distractors_falls_back_to_cued(self):
        question = _build(CHOICE, pool=["give in", "Give Up"])
        assert question.kind is CUED
        assert question.cue == "từ bỏ"
        assert not question.reports_score

    def test_the_fallback_respects_the_supported_formats(self):
        produce_only = SupportedFormats(frozenset({CHOICE, PRODUCE}))
        question = _build(CHOICE, pool=[], supported=produce_only)
        assert question.kind is PRODUCE
        # ... and on a card with its own typing box there is then nothing to draw.
        assert _build(CHOICE, pool=[], supported=produce_only, type_box=True) is None


class TestCued:
    def test_the_cue_field_is_the_hint(self):
        assert _build(CUED).cue == "từ bỏ"

    def test_an_answer_inside_the_cue_is_masked(self):
        fields = {**_FIELDS, "Meaning (vi)": "to give up: she gave up smoking"}
        assert _build(CUED, fields=fields).cue == "to g___ u_: she g___ u_ smoking"

    def test_an_empty_or_unset_cue_field_gives_the_first_letters(self):
        assert _build(CUED, fields={**_FIELDS, "Meaning (vi)": " "}).cue == "g___ u_"
        assert _build(CUED, OverlaySpec(answer_field="Phrasal")).cue == "g___ u_"

    def test_a_cue_field_that_is_the_answer_field_gives_the_first_letters(self):
        spec = OverlaySpec(answer_field="Phrasal", cue_field="Phrasal")
        assert _build(CUED, spec).cue == "g___ u_"


class TestProduce:
    def test_a_text_box_question(self):
        question = _build(PRODUCE)
        assert question.kind is PRODUCE and question.reports_score

    def test_no_second_box_on_a_card_with_its_own(self):
        assert _build(PRODUCE, type_box=True) is None

    def test_a_cued_question_still_draws_on_a_card_with_a_box(self):
        assert _build(CUED, type_box=True).cue == "từ bỏ"


class TestNothingToAsk:
    @pytest.mark.parametrize("fmt", [CHOICE, CUED, PRODUCE])
    def test_no_answer_field_no_overlay(self, fmt):
        assert _build(fmt, OverlaySpec()) is None

    @pytest.mark.parametrize("value", ["", "   ", "..."])
    def test_an_empty_answer_no_overlay(self, value):
        assert _build(CUED, fields={**_FIELDS, "Phrasal": value}) is None


class TestPayload:
    def _rendered(self, question) -> dict:
        js = question.render_js()
        prefix = "window.omniaOverlay && window.omniaOverlay.render("
        assert js.startswith(prefix) and js.endswith(");")
        return json.loads(js[len(prefix) : -2])

    def test_a_choice_names_the_right_option(self):
        question = _build(CHOICE)
        payload = self._rendered(question)
        assert payload["kind"] == "choice" and payload["card_id"] == 11
        assert payload["options"][payload["correct"]] == "give up"
        assert payload["flip_ms"] == FLIP_DELAY_MS
        assert payload["labels"]["show_answer"]

    def test_a_cued_payload_carries_the_hint_not_the_answer(self):
        payload = self._rendered(_build(CUED))
        assert payload["cue"] == "từ bỏ"
        assert "answer" not in payload and "options" not in payload

    def test_a_produce_payload_does_not_give_the_answer_away(self):
        payload = self._rendered(_build(PRODUCE))
        assert "give up" not in json.dumps(payload)


class TestAssets:
    def test_the_library_defines_render_clear_and_remove_once(self):
        assert "if (window.omniaOverlay)" in OVERLAY_LIB_JS
        for name in ("render", "clear", "remove"):
            assert f"{name}: {name}" in OVERLAY_LIB_JS
        assert 'omnia:" + PLUGIN + ":score:' in OVERLAY_LIB_JS
        assert "omnia-style-word_mastery" in OVERLAY_LIB_JS

    def test_every_css_rule_is_scoped_to_the_panel(self):
        body = re.sub(r"/\*.*?\*/", "", OVERLAY_CSS, flags=re.DOTALL)
        selectors = [
            part.strip()
            for block in body.split("}")
            if "{" in block
            for part in block.split("{")[0].split(",")
        ]
        assert selectors
        assert all("#omnia-mastery-overlay" in s for s in selectors), selectors

    def test_clear_and_remove_are_safe_without_the_library(self):
        assert CLEAR_JS.startswith("window.omniaOverlay && ")
        assert REMOVE_JS.startswith("window.omniaOverlay && ")
