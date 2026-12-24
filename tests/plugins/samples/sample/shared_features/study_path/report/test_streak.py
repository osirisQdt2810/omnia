"""The streak: days in a row with an answer, running from today or yesterday."""

from __future__ import annotations

from omnia.plugins.samples.sample.shared_features.study_path.report import (
    ReviewStreak,
    TodaySummary,
)
from omnia.plugins.samples.sample.shared_features.study_path.rules import Role


class TestReviewStreak:
    def test_through_today(self):
        assert ReviewStreak.of({98, 99, 100}, 100) == ReviewStreak(3, True)

    def test_still_running_from_yesterday(self):
        assert ReviewStreak.of({98, 99}, 100) == ReviewStreak(2, False)

    def test_broken_by_a_gap(self):
        assert ReviewStreak.of({95, 96, 100}, 100) == ReviewStreak(1, True)
        assert ReviewStreak.of({95, 96}, 100) == ReviewStreak(0, False)


class TestTodaySummary:
    def test_payload(self):
        summary = TodaySummary(
            reviews=12,
            streak=ReviewStreak(6, True),
            unlocked={Role.PRACTICE: (2, 3), Role.MOCK: (0, 1)},
        )

        assert summary.payload() == {
            "reviews": 12,
            "streak": {"days": 6, "active": True},
            "unlocked": {"practice": [2, 3], "mock": [0, 1]},
        }
