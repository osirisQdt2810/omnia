"""The form Level 1 calls for, from a card's own S and R, and when it is secure (ADR-091)."""

from __future__ import annotations

import pytest

from omnia.plugins.reviewing.memory_stage.asking.forms import AnswerForm, FormPolicy
from omnia.plugins.reviewing.memory_stage.asking.recall import CardState
from tests.plugins.reviewing.memory_stage.asking.recall_fakes import (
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


class TestSecure:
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
        assert not hasattr(policy, "audio_mid_retrievability")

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
