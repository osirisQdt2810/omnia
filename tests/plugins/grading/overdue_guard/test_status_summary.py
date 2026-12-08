"""Overdue Guard's line on the settings overview (``status_summary``)."""

from __future__ import annotations

from omnia.core.language.i18n import tr
from omnia.plugins.grading.overdue_guard import OverdueGuardPlugin


def _line(values: dict) -> str:
    return tr(OverdueGuardPlugin().status_summary(values))


class TestTheLine:
    def test_it_says_when_it_lowers_and_how_long_hard_waits(self):
        assert (
            _line({})
            == "Lowers to Hard from 0.8× the interval late · Hard waits at most 1.2× the "
            "interval"
        )

    def test_a_ceiling_in_days_is_said(self):
        assert _line({"hard_cap_days": 30}).endswith(
            "Hard waits at most 1.2× the interval and 30 days"
        )

    def test_force_again_switched_on_is_said(self):
        assert _line({"force_again_after_days": 7}).endswith(
            " · Again when Hard would wait over 7 days"
        )
