"""One part's score and its mark (:class:`PartScore`)."""

from __future__ import annotations

import pytest

from omnia.plugins.samples.sample.interview_speaking.step_through.scoring import (
    SAID,
    SELF,
    PartScore,
)


class TestTheMark:
    @pytest.mark.parametrize(
        ("score", "mark", "symbol"),
        [
            (1.0, "ok", "✓"),
            (0.8, "ok", "✓"),
            (0.79, "half", "◐"),
            (0.5, "half", "◐"),
            (0.2, "miss", "✗"),
        ],
    )
    def test_by_score(self, score, mark, symbol):
        payload = PartScore(0, SAID, score).payload()

        assert (payload["mark"], payload["symbol"]) == (mark, symbol)

    def test_a_part_answered_to_oneself_is_not_scored(self):
        score = PartScore(1, SELF)

        assert not score.scored and score.mark == "" and score.percent == "–"

    def test_a_score_is_kept_within_0_and_1(self):
        assert PartScore(0, SAID, 1.7).score == 1.0
        assert PartScore(0, SAID, -1).score == 0.0

    def test_skipped_is_zero(self):
        assert PartScore.skipped(2).payload()["percent"] == "0%"
