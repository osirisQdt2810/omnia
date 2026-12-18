"""The card's score from its parts', weighted by their words (:class:`CardScore`)."""

from __future__ import annotations

import pytest

from omnia.plugins.samples.sample.interview_speaking.step_through.scoring import (
    SAID,
    SELF,
    CardScore,
    PartScore,
    badge,
)


def _card(*scores, weights=(10, 10, 10, 10)):
    return CardScore.of(
        [
            PartScore(k, SAID if s is not None else SELF, s)
            for k, s in enumerate(scores)
        ],
        weights,
    )


class TestTheWeightedScore:
    def test_the_agreed_example(self):
        card = _card(1.0, 0.8, 0.0, 0.9)

        assert card.score == pytest.approx(0.675)
        assert card.words(0.64, 2) == "① 100% · ② 80% · ③ 0% · ④ 90% → 64% · Hard"

    def test_a_longer_part_weighs_more(self):
        card = _card(1.0, 0.0, weights=(30, 10))

        assert card.score == pytest.approx(0.75)

    def test_a_part_not_scored_is_left_out_and_none_counting_is_no_score(self):
        assert _card(1.0, None, weights=(10, 50)).score == 1.0
        assert _card(None, None, weights=(10, 10)).score is None

    def test_the_line_so_far(self):
        assert _card(1.0, None).line() == "① 100% · ② –"


class TestTheBands:
    @pytest.mark.parametrize(
        ("score", "ease"),
        [(0.49, 1), (0.5, 2), (0.79, 2), (0.8, 3), (0.95, 4), (1.0, 4)],
    )
    def test_each_cutoff_is_inclusive(self, score, ease):
        assert CardScore.ease_for(score) == ease

    def test_in_words(self):
        assert CardScore.bands() == "Again < 50% ≤ Hard < 80% ≤ Good < 95% ≤ Easy"


def test_badges_are_circled_numbers_then_bracketed():
    assert [badge(k) for k in (0, 3, 19, 20)] == ["①", "④", "⑳", "(21)"]
