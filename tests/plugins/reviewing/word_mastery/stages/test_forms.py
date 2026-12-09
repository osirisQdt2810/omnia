"""How a card is asked on this showing: choice, cue or type, from its own S and R (ADR-091)."""

from __future__ import annotations

import pytest

from omnia.plugins.reviewing.word_mastery.quiz import HintMaker, HintStyle
from omnia.plugins.reviewing.word_mastery.stages.forms import (
    AnswerForm,
    FormPolicy,
    ShowPlanner,
    Strength,
)
from omnia.plugins.reviewing.word_mastery.stages.memory import CardState
from omnia.plugins.reviewing.word_mastery.stages.template_spec import TemplateSpec
from tests.plugins.reviewing.word_mastery.stages.memory_fakes import (
    card_memory,
    memory_at,
)

_POLICY = FormPolicy()


class TestTheForm:
    @pytest.mark.parametrize(
        ("stability", "retrievability", "form"),
        [
            (2.3, 0.91, AnswerForm.CUE),  # day 3: too early to type
            (11, 0.90, AnswerForm.TYPE),  # day 14
            (46, 0.90, AnswerForm.TYPE),  # day 60
            (46, 0.85, AnswerForm.TYPE),  # two months away
            (46, 0.65, AnswerForm.CHOICE),  # about eight months away
            (11, 0.80, AnswerForm.CUE),  # lasted, but slipping
        ],
    )
    def test_the_table(self, stability, retrievability, form):
        assert _POLICY.form_for(memory_at(stability, retrievability)) is form

    def test_day_one_is_a_choice(self):
        assert (
            _POLICY.form_for(card_memory(0, 0, state=CardState.NEW))
            is AnswerForm.CHOICE
        )

    @pytest.mark.parametrize("state", [CardState.LEARNING, CardState.RELEARNING])
    def test_learning_and_relearning_are_a_choice(self, state):
        assert _POLICY.form_for(memory_at(30, 0.95, state=state)) is AnswerForm.CHOICE

    def test_a_lapse_this_session_is_a_choice(self):
        assert _POLICY.form_for(memory_at(30, 0.95, lapsed=True)) is AnswerForm.CHOICE


class TestStrength:
    def test_the_tiers(self):
        assert _POLICY.strength_for(memory_at(2, 0.95)) is Strength.WEAK
        assert _POLICY.strength_for(memory_at(5, 0.85)) is Strength.MID
        assert _POLICY.strength_for(memory_at(25, 0.90)) is Strength.STRONG
        assert _POLICY.strength_for(memory_at(25, 0.75)) is Strength.WEAK
        assert (
            _POLICY.strength_for(card_memory(0, 0, state=CardState.NEW))
            is Strength.WEAK
        )

    def test_secure(self):
        assert _POLICY.is_secure(memory_at(25, 0.90))
        assert not _POLICY.is_secure(memory_at(25, 0.80))
        assert not _POLICY.is_secure(memory_at(15, 0.95))
        assert not _POLICY.is_secure(memory_at(25, 0.90, lapsed=True))


class TestThePolicyIsReadLeniently:
    def test_stored_keys(self):
        policy = FormPolicy.of(
            {
                "choice_below": 0.6,
                "type_stability_days": 10,
                "unlock_stability_days": 30.0,
                "audio_mid_retrievability": 0.7,
            }
        )
        assert policy.choice_below == 0.6
        assert policy.type_stability_days == 10.0
        assert policy.secure_stability_days == 30.0
        assert policy.audio_mid_retrievability == 0.7

    def test_bad_values_are_defaults_and_out_of_range_is_clamped(self):
        policy = FormPolicy.of(
            {
                "choice_below": "high",
                "type_retrievability": 3,
                "type_stability_days": -1,
            }
        )
        assert policy.choice_below == 0.70
        assert policy.type_retrievability == 1.0
        assert policy.type_stability_days == 0.0
        assert FormPolicy.of({"choice_below": True}).choice_below == 0.70


class TestShowPlanner:
    SPEC = TemplateSpec(
        "mean2word", answer_field="Word", swap_from="Definition", swap_to="Example 1"
    )
    FIELDS = {"Word": "resilient", "Definition": "able to recover", "Example 1": "x"}

    def _plan(self, memory, *, card_id=1, reps=0, spec=SPEC, fields=None):
        return ShowPlanner(_POLICY, HintMaker()).plan(
            card_id=card_id,
            reps=reps,
            spec=spec,
            memory=memory,
            fields=self.FIELDS if fields is None else fields,
        )

    def test_a_self_asking_card_has_no_form(self):
        plan = self._plan(memory_at(25, 0.9), spec=TemplateSpec("word2mean"))
        assert plan.form is None and plan.strength is Strength.STRONG

    def test_the_seed_is_the_card_and_its_reviews(self):
        assert self._plan(memory_at(2, 0.9), card_id=7, reps=3).seed == "7:3"

    def test_a_cue_gets_a_hint_style(self):
        plan = self._plan(memory_at(3, 0.9))
        assert plan.form is AnswerForm.CUE
        assert isinstance(plan.hint, HintStyle)

    def test_a_cue_on_a_short_answer_has_no_hint(self):
        plan = self._plan(memory_at(3, 0.9), fields={"Word": "up"})
        assert plan.form is AnswerForm.CUE and plan.hint is None

    def test_the_swap_share_is_seeded_and_about_seventy_percent(self):
        hits = [self._plan(memory_at(10, 0.92), card_id=i).swap for i in range(1000)]
        assert 0.65 < sum(hits) / len(hits) < 0.75
        again = [self._plan(memory_at(10, 0.92), card_id=i).swap for i in range(1000)]
        assert again == hits

    def test_no_swap_when_the_other_field_is_empty_or_the_form_is_not_type(self):
        empty = {**self.FIELDS, "Example 1": "<br>"}
        assert not any(
            self._plan(memory_at(10, 0.92), card_id=i, fields=empty).swap
            for i in range(50)
        )
        assert not any(self._plan(memory_at(3, 0.9), card_id=i).swap for i in range(50))
