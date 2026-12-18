"""One adjustment: its value, its sources, and which total it adds to (ADR-112)."""

from __future__ import annotations

import pytest

from omnia.core.reviewer.ease_pipeline import (
    Adjustment,
    AdjustmentTotals,
    DifficultyReward,
    GradeSource,
    HelpPenalty,
)


class TestAnAdjustment:
    def test_the_interface_cannot_be_built(self):
        with pytest.raises(TypeError):
            Adjustment(0.1, {GradeSource.TYPED}, "x")  # type: ignore[abstract]

    @pytest.mark.parametrize(("declared", "kept"), [(1.7, 1.0), (-0.3, 0.0)])
    def test_its_value_is_clamped(self, declared, kept):
        assert HelpPenalty(declared, {GradeSource.TYPED}, "hint").value == kept

    def test_its_sources_are_read_from_any_iterable_of_names(self):
        penalty = HelpPenalty(0.1, ["typed", GradeSource.SPOKEN], "hint")

        assert penalty.sources == frozenset({GradeSource.TYPED, GradeSource.SPOKEN})
        assert penalty.applies_to(GradeSource.SPOKEN)
        assert not penalty.applies_to(GradeSource.CHOICE)

    def test_owned_by_stamps_the_owner_and_keeps_the_rest(self):
        penalty = HelpPenalty(0.1, {GradeSource.TYPED}, "hint")

        owned = penalty.owned_by("stages")

        assert (owned.owner, owned.value, owned.label) == ("stages", 0.1, "hint")
        assert penalty.owner == ""

    def test_a_penalty_and_a_reward_of_one_value_differ(self):
        sources = {GradeSource.TYPED}

        assert HelpPenalty(0.5, sources, "x") != DifficultyReward(0.5, sources, "x")


class TestWhichTotalItAddsTo:
    def test_a_help_penalty_adds_to_the_penalty(self):
        totals = AdjustmentTotals()
        HelpPenalty(0.2, {GradeSource.TYPED}, "hint").combine_into(totals)

        assert (totals.penalty, totals.reward) == (0.2, 0.0)
        assert totals.steps == (("hint", -0.2),)

    def test_a_difficulty_reward_adds_to_the_reward(self):
        totals = AdjustmentTotals()
        DifficultyReward(0.5, {GradeSource.TYPED}, "Level 2").combine_into(totals)

        assert (totals.penalty, totals.reward) == (0.0, 0.5)
        assert totals.steps == (("Level 2", 0.5),)
