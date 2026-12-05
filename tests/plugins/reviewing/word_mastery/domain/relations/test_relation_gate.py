"""The relation gate: when a word's relation cards unlock, stay, or are held back."""

from __future__ import annotations

import pytest

from omnia.plugins.reviewing.word_mastery.domain.memory import MasteryStage, WordMastery
from omnia.plugins.reviewing.word_mastery.domain.relations.relation_gate import (
    RelationAction,
    RelationGate,
)


class TestRelationGate:
    gate = RelationGate()

    @staticmethod
    def _word(stability: float, r: float, *, unsettled: bool = False) -> WordMastery:
        return WordMastery(MasteryStage.TRANSFER, r, stability, unsettled)

    def test_a_secure_word_unlocks(self):
        decision = self.gate.decide(self._word(25.0, 0.9), released=False)
        assert decision is RelationAction.UNLOCK

    @pytest.mark.parametrize(
        ("stability", "r"), [(20.0, 0.95), (25.0, 0.84)]
    )  # one bar missed each
    def test_a_word_short_of_the_bar_stays_locked(self, stability, r):
        decision = self.gate.decide(self._word(stability, r), released=False)
        assert decision is RelationAction.LOCK

    def test_an_unsettled_word_never_unlocks(self):
        decision = self.gate.decide(
            self._word(40.0, 0.99, unsettled=True), released=False
        )
        assert decision is RelationAction.LOCK

    def test_a_released_word_holding_up_is_kept(self):
        # Below the unlock bar but above the hold bar: the gap that stops flip-flopping.
        decision = self.gate.decide(self._word(10.0, 0.82), released=True)
        assert decision is RelationAction.KEEP

    def test_a_released_word_after_a_break_is_held_back(self):
        decision = self.gate.decide(self._word(30.0, 0.75), released=True)
        assert decision is RelationAction.HOLD

    def test_a_released_word_just_failed_is_held_back(self):
        decision = self.gate.decide(
            self._word(30.0, 0.95, unsettled=True), released=True
        )
        assert decision is RelationAction.HOLD
