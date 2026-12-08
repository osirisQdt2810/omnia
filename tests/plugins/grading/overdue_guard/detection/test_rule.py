"""The overdue rule's trust mark and Force Again (``detection/rule.py``)."""

from __future__ import annotations

import pytest

from omnia.plugins.grading.overdue_guard.detection.rule import OverdueRule

# A 10-day card reviewed 12 days late: overdue at 0.8×.
_LATE = {"ivl_days": 10, "late_days": 12}


def _rule(**kw) -> OverdueRule:
    return OverdueRule(
        ratio=0.8,
        min_days=2,
        force_again_after_days=kw.get("force_again_after_days", 0),
        trust_measured_from=kw.get("trust_measured_from", 0.9),
    )


class TestTheTrustMark:
    @pytest.mark.parametrize(
        ("score", "forced"),
        [(0.95, None), (0.9, None), (0.89, 2)],  # above, at, below the mark
    )
    def test_a_measured_good_stands_from_the_mark(self, score, forced):
        assert _rule().forced_ease(3, hard_ivl_days=3, score=score, **_LATE) == forced

    def test_a_measured_easy_is_weighed_the_same(self):
        assert _rule().forced_ease(4, hard_ivl_days=3, score=0.5, **_LATE) == 2
        assert _rule().forced_ease(4, hard_ivl_days=3, score=1.0, **_LATE) is None

    def test_a_measured_hard_stays_hard(self):
        assert _rule().forced_ease(2, hard_ivl_days=3, score=0.2, **_LATE) is None

    def test_a_measured_again_is_left_alone(self):
        assert _rule().forced_ease(1, hard_ivl_days=3, score=0.0, **_LATE) is None

    def test_trusts_counts_the_mark_itself(self):
        rule = _rule(trust_measured_from=0.85)
        assert rule.trusts(0.85) and not rule.trusts(0.849)

    def test_a_card_not_overdue_keeps_a_measurement_under_the_mark(self):
        assert (
            _rule().forced_ease(3, 10, late_days=1, hard_ivl_days=3, score=0.1) is None
        )


class TestForceAgain:
    def test_it_fires_for_a_press_when_hard_would_wait_too_long(self):
        rule = _rule(force_again_after_days=7)
        assert rule.forced_ease(3, hard_ivl_days=30, **_LATE) == 1

    @pytest.mark.parametrize("score", [0.0, 0.5, 0.89])
    def test_a_measured_grade_never_becomes_again(self, score):
        rule = _rule(force_again_after_days=7)
        assert rule.forced_ease(3, hard_ivl_days=300, score=score, **_LATE) == 2

    def test_off_a_press_is_lowered_to_hard(self):
        assert _rule().forced_ease(3, hard_ivl_days=300, **_LATE) == 2


class TestItsStatus:
    def test_a_capped_hard_says_both_intervals(self):
        status = _rule().status("og", "Overdue Guard", 10, 12, 30, capped_days=12)

        assert status.state == "Hard: 30 days → 12 days"
        assert status.intervals_by_ease() == {2: 12 * 86_400}
        assert status.applies is True

    def test_without_a_cap_no_interval_is_given(self):
        status = _rule().status("og", "Overdue Guard", 10, 12, 11)

        assert status.state == "overdue → Hard"
        assert status.intervals == ()

    def test_a_measured_hard_within_the_cap_is_not_acted_on(self):
        status = _rule().status("og", "Overdue Guard", 10, 12, 11, ease=2, score=0.5)

        assert status.applies is False
        assert status.reason.endswith(
            "measured Hard, and Anki's wait is within the cap."
        )

    def test_a_measured_hard_beyond_the_cap_is(self):
        status = _rule().status(
            "og", "Overdue Guard", 10, 12, 30, ease=2, score=0.5, capped_days=12
        )

        assert status.applies is True
        assert status.reason.endswith(
            "measured Hard, and Hard waits 12 days instead of 30 days."
        )

    def test_a_measured_again_stands(self):
        status = _rule().status("og", "Overdue Guard", 10, 12, 3, ease=1, score=0.0)

        assert (status.state, status.applies) == ("overdue: Again stands", False)
        assert status.reason.endswith("Again is never changed.")

    def test_a_measurement_under_the_mark_says_both_numbers(self):
        status = _rule().status("og", "Overdue Guard", 10, 12, 3, score=0.85)

        assert status.reason == (
            "12 days late on a 10-day interval; measured 85% < 90%: Good is lowered to "
            "Hard."
        )
