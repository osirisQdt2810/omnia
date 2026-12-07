"""The answer overlay's decisions: settings, what is asked per format, and its payload."""

from __future__ import annotations

import json
import re

import pytest

from omnia.core.reviewer.voice_input import Expectation
from omnia.plugins.reviewing.word_mastery.config import TemplateRole
from omnia.plugins.reviewing.word_mastery.domain.formats import (
    RecallFormat,
    SupportedFormats,
)
from omnia.plugins.reviewing.word_mastery.domain.overlay.builder import (
    FLIP_DELAY_MS,
    LABELS,
    PANEL_CHOICE,
    PANEL_HINT,
    PANEL_SAY,
    PANEL_SELF_MARK,
    PANEL_TYPE,
    OverlayBuilder,
)
from omnia.plugins.reviewing.word_mastery.domain.overlay.quiz import ScopedPool
from omnia.plugins.reviewing.word_mastery.domain.overlay.spec import (
    OVERLAY_DEFAULT_ROLES,
    OVERLAY_KEYS,
    OverlaySpec,
    role_key,
)
from omnia.plugins.reviewing.word_mastery.domain.roles import NoteTypeRoles
from omnia.plugins.reviewing.word_mastery.integration.answer_overlay import (
    CLEAR_JS,
    OVERLAY_CSS,
    OVERLAY_LIB_JS,
    REMOVE_JS,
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
    pool = kwargs.get("pool", _POOL)
    kwargs["pool"] = ScopedPool(
        row if isinstance(row, tuple) else (row, "", "") for row in pool
    )
    return OverlayBuilder().build(spec, fmt, fields or _FIELDS, **kwargs)


class TestDefaultRoles:
    def test_one_rule_for_the_spec_and_the_dialog(self):
        # The dialog shows TemplateRole; the reviewer reads NoteTypeRoles: both go through
        # OVERLAY_DEFAULT_ROLES, so they cannot disagree.
        for role in TemplateRole:
            assert role.overlay_default is (role.key in OVERLAY_DEFAULT_ROLES)
        assert {role_key(t, _ROLES) for t in ("Meaning → Phrasal", "Example")} == {
            "truth",
            "core",
        }
        assert role_key("Other particles", _ROLES) == "relation"
        assert TemplateRole.CORE.overlay_default and TemplateRole.TRUTH.overlay_default
        assert not TemplateRole.RELATION.overlay_default
        assert not TemplateRole.UNUSED.overlay_default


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

    def test_the_spoken_and_scope_keys_are_read(self):
        spec = OverlaySpec.of(
            {
                "answer_field": "Answer",
                "cue_phrases_field": " KeyPhrases ",
                "group_field": "Section",
                "distinct_field": "Topic",
                "answer_mode": "say",
            }
        )
        assert spec.spoken and spec.answer_mode == "say"
        assert spec.pool_fields() == ("Answer", "Section", "Topic")
        assert spec.fields() == ["Answer", "KeyPhrases", "Section", "Topic"]
        assert OverlaySpec(answer_field="A").pool_fields() == ("A", "", "")

    @pytest.mark.parametrize("stored", [None, "write", 3, "", "SAY"])
    def test_an_unknown_answer_mode_reads_as_typing(self, stored):
        spec = OverlaySpec.of({"answer_field": "A", "answer_mode": stored})
        assert spec.answer_mode == "type" and not spec.spoken
        assert spec.active

    def test_every_new_key_is_an_overlay_key(self):
        for key in (
            "cue_phrases_field",
            "group_field",
            "distinct_field",
            "answer_mode",
        ):
            assert key in OVERLAY_KEYS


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
        assert (
            _build(CHOICE, pool=[], supported=produce_only, typed_fields=("Phrasal",))
            is None
        )


class TestScopedChoice:
    _SPEC = OverlaySpec(
        answer_field="Answer", group_field="Section", distinct_field="Topic"
    )
    _ROWS = [
        ("we cut the scope early", "Behavioural", "Deadlines"),
        ("we shipped in two weeks", "Behavioural", "Deadlines"),
        ("i asked my lead for help", "Behavioural", "Conflict"),
        ("i listened to both sides first", "Behavioural", "Conflict"),
        ("we added a cache in front", "System design", "Caching"),
        ("we kept a write ahead log", "System design", "Storage"),
    ]
    _FIELDS = {
        "Answer": "we cut the scope early",
        "Section": "Behavioural",
        "Topic": "Deadlines",
    }

    def test_same_section_first_never_the_same_topic(self):
        question = _build(CHOICE, self._SPEC, self._FIELDS, pool=self._ROWS)
        assert question.kind is CHOICE
        assert "we shipped in two weeks" not in question.options
        assert {"i asked my lead for help", "i listened to both sides first"} <= set(
            question.options
        )

    def test_sentence_long_options_are_stacked(self):
        question = _build(CHOICE, self._SPEC, self._FIELDS, pool=self._ROWS)
        assert question.stack
        assert _payload(question)["stack"] is True
        assert not _build(CHOICE).stack  # phrasal verbs keep two columns

    def test_written_options_still_come_first(self):
        spec = OverlaySpec(
            answer_field="Answer", choices_field="Options", distinct_field="Topic"
        )
        fields = {**self._FIELDS, "Options": "a || b || c"}
        question = _build(CHOICE, spec, fields, pool=self._ROWS)
        assert sorted(question.options) == ["a", "b", "c", "we cut the scope early"]


_SPOKEN = OverlaySpec(
    answer_field="Back",
    cue_field="Cue",
    cue_phrases_field="KeyPhrases",
    answer_mode="say",
)
_SPOKEN_FIELDS = {
    "Back": "We shipped it in two weeks by cutting the scope early",
    "Cue": "deadline story",
    "KeyPhrases": "cutting the scope || two weeks || on budget",
}


class TestSpokenAnswers:
    def test_cued_hides_the_key_phrases_in_the_answer(self):
        question = _build(CUED, _SPOKEN, _SPOKEN_FIELDS)
        assert question.cue == "We shipped it in t__ w____ by c______ t__ s____ early"
        assert question.phrases == ("two weeks", "cutting the scope")

    def test_the_learner_marks_a_spoken_cue_unless_auto_flip_grades_it(self):
        marked = _build(CUED, _SPOKEN, _SPOKEN_FIELDS)
        assert marked.self_mark and marked.reports_score
        hands_free = _build(CUED, _SPOKEN, _SPOKEN_FIELDS, hands_free=True)
        assert not hands_free.self_mark and not hands_free.reports_score
        assert hands_free.cue == marked.cue

    def test_a_typed_note_type_never_self_marks(self):
        spec = OverlaySpec(answer_field="Back", cue_phrases_field="KeyPhrases")
        question = _build(CUED, spec, _SPOKEN_FIELDS)
        assert question.phrases and not question.self_mark
        assert not question.reports_score

    def test_no_phrase_found_falls_back_to_the_cue_field_then_the_letters(self):
        fields = {**_SPOKEN_FIELDS, "KeyPhrases": "on budget"}
        question = _build(CUED, _SPOKEN, fields)
        assert question.cue == "deadline story" and question.phrases == ()
        no_cue = {**fields, "Cue": ""}
        assert _build(CUED, _SPOKEN, no_cue).cue.startswith("W_ s______ i_ i_ t__")

    def test_produce_asks_to_say_it_and_measures_nothing(self):
        question = _build(PRODUCE, _SPOKEN, _SPOKEN_FIELDS)
        assert question.kind is PRODUCE and question.spoken
        assert not question.reports_score

    def test_a_card_with_its_own_typing_box_still_gets_no_produce_panel(self):
        assert _build(PRODUCE, _SPOKEN, _SPOKEN_FIELDS, typed_fields=("Back",)) is None

    def test_the_spelling_split_follows_the_answer_mode(self):
        fields = {"Back": "come to terms with something; accept", "Options": "accept"}
        typed = OverlaySpec(answer_field="Back", choices_field="Options")
        spoken = OverlaySpec(
            answer_field="Back", choices_field="Options", answer_mode="say"
        )
        pool = ["take it on", "let it go", "face up to it"]
        # Typed: "accept" is a spelling of the answer, so it is no wrong option.
        assert "accept" not in _build(CHOICE, typed, fields, pool=pool).options
        assert _build(CUED, typed, fields).cue == "c___ t_ t____ w___ s________"
        # Spoken: the whole sentence is the answer, and "accept" is another option.
        assert "accept" in _build(CHOICE, spoken, fields, pool=pool).options

    @pytest.mark.parametrize(
        ("fmt", "spec", "hands_free", "panel", "scored"),
        [
            (CHOICE, _SPOKEN, False, "choice", True),
            (CUED, _SPOKEN, False, "self_mark", True),
            (CUED, _SPOKEN, True, "hint", False),
            (CUED, OverlaySpec(answer_field="Back"), False, "hint", False),
            (PRODUCE, _SPOKEN, False, "say", False),
            (PRODUCE, OverlaySpec(answer_field="Back"), False, "type", True),
        ],
    )
    def test_one_panel_decides_the_drawing_and_the_score(
        self, fmt, spec, hands_free, panel, scored
    ):
        pool = ["We kept it simple", "We asked for more time", "I wrote a short memo"]
        question = _build(fmt, spec, _SPOKEN_FIELDS, pool=pool, hands_free=hands_free)
        assert question.panel == panel and question.reports_score is scored
        assert _payload(question)["panel"] == panel

    def test_a_spoken_choice_is_still_scored(self):
        pool = ["We kept it simple", "We asked for more time", "I wrote a short memo"]
        question = _build(CHOICE, _SPOKEN, _SPOKEN_FIELDS, pool=pool)
        assert question.kind is CHOICE and question.reports_score


class TestAnsweredAloud:
    """What the panel declares to the voice input seam: what a spoken answer fills."""

    def test_a_choice_is_picked_from_its_options_as_shown(self):
        question = _build(CHOICE)

        assert question.voice_expectation == Expectation("choice", question.options)

    def test_a_typing_box_takes_the_words(self):
        question = _build(PRODUCE, OverlaySpec(answer_field="Phrasal"))

        assert question.voice_expectation == Expectation("text")

    def test_a_cue_or_a_prompt_to_say_it_takes_nothing(self):
        pool = ["We kept it simple", "We asked for more time", "I wrote a short memo"]

        assert _build(CUED).voice_expectation is None
        assert (
            _build(PRODUCE, _SPOKEN, _SPOKEN_FIELDS, pool=pool).voice_expectation
            is None
        )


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
        assert _build(PRODUCE, typed_fields=("Phrasal",)) is None
        # Any typing box counts, even one asking for another field: one box is enough.
        assert _build(PRODUCE, typed_fields=("Meaning",)) is None

    def test_a_cued_question_still_draws_on_a_card_with_a_box(self):
        assert _build(CUED, typed_fields=("Phrasal",)).cue == "từ bỏ"

    def test_a_choice_fills_the_box_only_when_it_asks_for_the_answer_field(self):
        assert _build(CHOICE, typed_fields=("Phrasal",)).fill_type_box
        assert not _build(CHOICE, typed_fields=("Meaning",)).fill_type_box
        assert not _build(CHOICE).fill_type_box


class TestNothingToAsk:
    @pytest.mark.parametrize("fmt", [CHOICE, CUED, PRODUCE])
    def test_no_answer_field_no_overlay(self, fmt):
        assert _build(fmt, OverlaySpec()) is None

    @pytest.mark.parametrize("value", ["", "   ", "..."])
    def test_an_empty_answer_no_overlay(self, value):
        assert _build(CUED, fields={**_FIELDS, "Phrasal": value}) is None


def _payload(question) -> dict:
    """The object ``render_js`` hands to ``window.omniaOverlay.render``."""
    js = question.render_js()
    prefix = "window.omniaOverlay && window.omniaOverlay.render("
    assert js.startswith(prefix) and js.endswith(");")
    return json.loads(js[len(prefix) : -2])


class TestPayload:
    def _rendered(self, question) -> dict:
        return _payload(question)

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
        assert payload["panel"] == "type"

    def test_a_self_marked_cue_carries_the_answer_and_its_parts(self):
        payload = self._rendered(_build(CUED, _SPOKEN, _SPOKEN_FIELDS))
        assert payload["panel"] == "self_mark"
        assert payload["answer"] == _SPOKEN_FIELDS["Back"]
        assert payload["phrases"] == ["two weeks", "cutting the scope"]
        assert payload["cue"].startswith("We shipped it in t__ w____")

    def test_without_masked_phrases_the_whole_answer_is_the_one_part(self):
        fields = {**_SPOKEN_FIELDS, "KeyPhrases": ""}
        payload = self._rendered(_build(CUED, _SPOKEN, fields))
        assert payload["phrases"] == ["I said it"]
        assert payload["answer"] == _SPOKEN_FIELDS["Back"]

    def test_a_hands_free_cue_does_not_give_the_answer_away(self):
        payload = self._rendered(_build(CUED, _SPOKEN, _SPOKEN_FIELDS, hands_free=True))
        assert payload["panel"] == "hint"
        assert "answer" not in payload and "phrases" not in payload

    def test_a_spoken_produce_payload_has_no_answer_either(self):
        payload = self._rendered(_build(PRODUCE, _SPOKEN, _SPOKEN_FIELDS))
        assert payload["kind"] == "produce" and payload["panel"] == "say"
        assert "two weeks" not in json.dumps(payload)

    @pytest.mark.parametrize("language", ["en", "vi"])
    def test_every_label_is_resolved_into_the_language(self, language):
        from omnia.core.language import i18n

        i18n.set_language(language)
        labels = self._rendered(_build(CUED, _SPOKEN, _SPOKEN_FIELDS))["labels"]
        assert set(labels) == set(LABELS)
        for key in ("say", "show_parts", "mark", "done", "said_it"):
            expected = LABELS[key].vi if language == "vi" else str(LABELS[key])
            assert labels[key] == expected


class TestAssets:
    def test_the_library_defines_render_clear_and_remove_once(self):
        assert "if (window.omniaOverlay)" in OVERLAY_LIB_JS
        for name in ("render", "clear", "remove"):
            assert f"{name}: {name}" in OVERLAY_LIB_JS
        assert 'omnia:" + PLUGIN + ":score:' in OVERLAY_LIB_JS
        # The spoken formats: a prompt to say it, and the learner's own marks.
        for name in ("function say(", "function selfMark(", "p.labels.show_parts"):
            assert name in OVERLAY_LIB_JS
        # The page draws whatever Python decided: every panel value has its function.
        panels = "{ choice: choice, hint: hint, self_mark: selfMark, type: produce, say: say }"
        assert f"var PANELS = {panels};" in OVERLAY_LIB_JS
        for name in (
            PANEL_CHOICE,
            PANEL_HINT,
            PANEL_SELF_MARK,
            PANEL_TYPE,
            PANEL_SAY,
        ):
            assert f" {name}: " in panels
        # The card is turned over by Python, never by a bare pycmd("ans").
        assert 'omnia:" + PLUGIN + ":flip:' in OVERLAY_LIB_JS
        assert '"ans"' not in OVERLAY_LIB_JS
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
