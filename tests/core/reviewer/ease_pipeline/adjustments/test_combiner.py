"""The formula: s'' = R + (1 − R)(1 − P)·s, per grader (ADR-112)."""

from __future__ import annotations

import pytest

from omnia.core.reviewer.ease_pipeline import (
    AdjustedScore,
    AdjustmentCombiner,
    DifficultyReward,
    GradeSource,
    HelpPenalty,
)

SOURCES = {GradeSource.TYPED}
SCORES = [0.0, 0.1, 0.4, 0.5, 0.75, 0.855, 0.95, 0.99, 1.0]


def _penalty(value: float, label: str = "hint") -> HelpPenalty:
    return HelpPenalty(value, SOURCES, label)


def _reward(value: float, label: str = "Level 2") -> DifficultyReward:
    return DifficultyReward(value, SOURCES, label)


def _adjust(score: float, *adjustments) -> AdjustedScore:
    return AdjustmentCombiner().adjust(score, adjustments)


class TestTheTotals:
    def test_penalties_combine_as_independent_deductions(self):
        totals = AdjustmentCombiner().totals([_penalty(0.1), _penalty(0.1)])

        assert totals.penalty == pytest.approx(0.19)

    def test_rewards_combine_the_same_way(self):
        totals = AdjustmentCombiner().totals([_reward(0.5), _reward(0.5)])

        assert totals.reward == pytest.approx(0.75)

    def test_one_value_reads_back_exactly(self):
        assert AdjustmentCombiner().totals([_penalty(0.2)]).penalty == 0.2

    def test_penalties_are_listed_before_rewards(self):
        totals = AdjustmentCombiner().totals([_reward(0.5), _penalty(0.05)])

        assert totals.steps == (("hint", -0.05), ("Level 2", 0.5))


class TestTheFormula:
    @pytest.mark.parametrize("score", SCORES)
    def test_no_adjustment_leaves_the_score_unchanged(self, score):
        adjusted = _adjust(score)

        assert adjusted.final == score and adjusted.steps == ()
        assert adjusted == AdjustedScore.unchanged(score)

    @pytest.mark.parametrize("score", SCORES)
    @pytest.mark.parametrize("penalty", [0.03, 0.05, 0.2])
    def test_a_penalty_alone_is_the_old_help_deduction(self, score, penalty):
        assert _adjust(score, _penalty(penalty)).final == score * (1.0 - penalty)

    @pytest.mark.parametrize("reward", [0.0, 0.3, 0.5, 0.9])
    @pytest.mark.parametrize("penalty", [0.0, 0.05, 0.5])
    def test_the_lowest_score_is_the_reward(self, reward, penalty):
        adjusted = _adjust(0.0, _penalty(penalty), _reward(reward))

        assert adjusted.final == pytest.approx(reward)
        assert all(
            _adjust(s, _penalty(penalty), _reward(reward)).final >= adjusted.final
            for s in SCORES
        )

    @pytest.mark.parametrize("score", SCORES)
    @pytest.mark.parametrize("penalty", [0.0, 0.05])
    def test_only_a_perfect_unpenalised_answer_reaches_one(self, score, penalty):
        final = _adjust(score, _penalty(penalty), _reward(0.5)).final

        if score == 1.0 and penalty == 0.0:
            assert final == 1.0
        else:
            assert final < 1.0

    def test_the_gain_shrinks_as_the_score_rises(self):
        gains = [_adjust(s, _reward(0.5)).final - s for s in SCORES]

        assert gains == sorted(gains, reverse=True)
        assert gains[-1] == 0.0

    @pytest.mark.parametrize(
        ("score", "final"),
        [(1.0, 1.0), (0.95, 0.975), (0.75, 0.875), (0.40, 0.70), (0.0, 0.50)],
    )
    def test_the_level_two_table(self, score, final):
        assert _adjust(score, _reward(0.5)).final == pytest.approx(final)

    def test_the_penalty_is_paid_before_the_reward(self):
        adjusted = _adjust(0.855, _reward(0.5), _penalty(0.05))

        assert adjusted.final == pytest.approx(0.5 + 0.5 * 0.95 * 0.855)
        assert (adjusted.raw, adjusted.penalty, adjusted.reward) == (0.855, 0.05, 0.5)


class TestTheWords:
    def test_each_adjustment_by_its_kind_label_and_value(self):
        adjusted = _adjust(0.8, _penalty(0.05), _reward(0.5))

        assert adjusted.words() == "penalty (hint −5%) · reward (Level 2 +50%)"

    def test_in_vietnamese(self):
        from omnia.core.language import i18n
        from omnia.core.language.i18n import Text

        i18n.set_language("vi")
        hint = HelpPenalty(0.05, SOURCES, Text("cue hint", "gợi ý cue"))
        adjusted = _adjust(0.8, hint, _reward(0.5, "Memory Stages Level 2"))

        assert adjusted.words() == (
            "phạt (gợi ý cue −5%) · thưởng (Memory Stages Level 2 +50%)"
        )

    def test_each_kind_lists_its_items_in_one_group(self):
        adjusted = _adjust(
            0.8,
            _penalty(0.1, "cue hint"),
            _penalty(0.2, "looked it up"),
            _reward(0.5, "Memory Stages Level 2"),
        )

        assert adjusted.words() == (
            "penalty (cue hint −10%, looked it up −20%) · "
            "reward (Memory Stages Level 2 +50%)"
        )

    def test_a_kind_with_none_is_left_out(self):
        adjusted = _adjust(0.8, _reward(0.5, "Memory Stages Level 2"))

        assert adjusted.words() == "reward (Memory Stages Level 2 +50%)"

    def test_nothing_adjusted_says_nothing(self):
        assert _adjust(0.86).words() == ""

    @pytest.mark.parametrize(
        ("value", "said"), [(0.755, "75.5%"), (0.5, "50%"), (0.12345, "12.3%")]
    )
    def test_a_percent_has_one_decimal_at_most(self, value, said):
        assert AdjustedScore.percent(value) == said
