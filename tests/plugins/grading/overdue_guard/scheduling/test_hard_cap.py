"""The cap on a late Hard's interval (``scheduling/hard_cap.py``)."""

from __future__ import annotations

import pytest

from omnia.plugins.grading.overdue_guard.scheduling import HardCap


class TestTheLimit:
    def test_it_is_the_old_interval_times_the_factor(self):
        assert HardCap(1.2).limit(10) == 12
        assert HardCap(2.0).limit(30) == 60

    def test_it_rounds_half_up(self):
        # 15 × 1.5 = 22.5: a learner reads 23 (Python's round would say 22).
        assert HardCap(1.5).limit(15) == 23

    def test_a_ceiling_in_days_lowers_it(self):
        assert HardCap(2.0, max_days=15).limit(10) == 15

    def test_the_lower_of_factor_and_days_wins(self):
        assert HardCap(1.2, max_days=30).limit(10) == 12

    def test_no_ceiling_at_zero(self):
        assert HardCap(3.0, max_days=0).limit(100) == 300

    @pytest.mark.parametrize(
        ("cap", "old"), [(HardCap(1.0), 10), (HardCap(1.2, 3), 10)]
    )
    def test_it_is_always_at_least_a_day_more(self, cap, old):
        assert cap.limit(old) == old + 1

    def test_a_short_card_still_gets_a_day_more(self):
        assert HardCap(1.2).limit(1) == 2


class TestShortening:
    def test_a_longer_hard_is_shortened_to_the_limit(self):
        assert HardCap(1.2).shortened(10, 30) == 12

    @pytest.mark.parametrize("scheduled", [12, 11, 5])
    def test_a_hard_within_the_limit_is_kept(self, scheduled):
        # Only shortens, never lengthens.
        assert HardCap(1.2).shortened(10, scheduled) is None

    def test_a_fraction_over_the_limit_counts(self):
        assert HardCap(1.2).shortened(10, 12.4) == 12
