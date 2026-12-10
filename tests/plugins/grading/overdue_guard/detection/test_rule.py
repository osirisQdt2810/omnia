"""The overdue rule's trusted sources and Force Again (``detection/rule.py``)."""

from __future__ import annotations

import pytest

from omnia.core.reviewer.ease_pipeline import GradeSource
from omnia.plugins.grading.overdue_guard.detection.rule import OverdueRule

TYPED, SPOKEN, CHOICE = GradeSource.TYPED, GradeSource.SPOKEN, GradeSource.CHOICE

# A 10-day card reviewed 12 days late: overdue at 0.8×.
_LATE = {"ivl_days": 10, "late_days": 12}


def _rule(**kw) -> OverdueRule:
    return OverdueRule(
        ratio=0.8,
        min_days=2,
        force_again_after_days=kw.get("force_again_after_days", 0),
        trusted=kw.get("trusted", frozenset({TYPED, SPOKEN})),
    )


class TestTrustedSources:
    @pytest.mark.parametrize(
        ("source", "forced"), [(TYPED, None), (SPOKEN, None), (CHOICE, 2)]
    )
    def test_a_measured_good_stands_when_its_source_is_trusted(self, source, forced):
        assert _rule().forced_ease(3, hard_ivl_days=3, source=source, **_LATE) == forced

    def test_a_measured_easy_is_weighed_the_same(self):
        assert _rule().forced_ease(4, hard_ivl_days=3, source=CHOICE, **_LATE) == 2
        assert _rule().forced_ease(4, hard_ivl_days=3, source=TYPED, **_LATE) is None

    def test_a_measured_hard_stays_hard(self):
        assert _rule().forced_ease(2, hard_ivl_days=3, source=CHOICE, **_LATE) is None

    def test_a_measured_again_is_left_alone(self):
        assert _rule().forced_ease(1, hard_ivl_days=3, source=CHOICE, **_LATE) is None

    def test_trusts_reads_the_ticks(self):
        rule = _rule(trusted=frozenset({CHOICE}))
        assert rule.trusts(CHOICE) and not rule.trusts(TYPED)
        assert not rule.trusts(None) and not rule.trusts(GradeSource.BUTTON)

    def test_a_press_named_as_such_is_a_press(self):
        rule = _rule(force_again_after_days=7)
        assert (
            rule.forced_ease(3, hard_ivl_days=30, source=GradeSource.BUTTON, **_LATE)
            == 1
        )

    def test_a_card_not_overdue_keeps_an_untrusted_measurement(self):
        assert (
            _rule().forced_ease(3, 10, late_days=1, hard_ivl_days=3, source=CHOICE)
            is None
        )


class TestForceAgain:
    def test_it_fires_for_a_press_when_hard_would_wait_too_long(self):
        rule = _rule(force_again_after_days=7)
        assert rule.forced_ease(3, hard_ivl_days=30, **_LATE) == 1

    @pytest.mark.parametrize("source", [TYPED, SPOKEN, CHOICE])
    def test_a_measured_grade_never_becomes_again(self, source):
        rule = _rule(force_again_after_days=7, trusted=frozenset())
        assert rule.forced_ease(3, hard_ivl_days=300, source=source, **_LATE) == 2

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
        status = _rule().status(
            "og", "Overdue Guard", 10, 12, 11, ease=2, source=CHOICE
        )

        assert status.applies is False
        assert status.reason.endswith(
            "measured Hard, and Anki's wait is within the cap."
        )

    def test_a_measured_hard_beyond_the_cap_is(self):
        status = _rule().status(
            "og", "Overdue Guard", 10, 12, 30, ease=2, source=CHOICE, capped_days=12
        )

        assert status.applies is True
        assert status.reason.endswith(
            "measured Hard, and Hard waits 12 days instead of 30 days."
        )

    def test_a_measured_again_stands(self):
        status = _rule().status("og", "Overdue Guard", 10, 12, 3, ease=1, source=CHOICE)

        assert (status.state, status.applies) == ("overdue: Again stands", False)
        assert status.reason.endswith("Again is never changed.")

    def test_an_untrusted_measurement_says_its_source(self):
        status = _rule().status("og", "Overdue Guard", 10, 12, 3, source=CHOICE)

        assert status.reason == (
            "12 days late on a 10-day interval; a choice or quiz is not a trusted answer: "
            "Good is lowered to Hard."
        )

    def test_a_trusted_measurement_says_so(self):
        status = _rule().status("og", "Overdue Guard", 10, 12, 3, source=TYPED)

        assert (status.state, status.applies) == ("keeps measured Good", False)
        assert status.reason == (
            "12 days late on a 10-day interval; measured off a typed answer, a trusted "
            "answer: recall proven after the delay, so the grade stands."
        )
