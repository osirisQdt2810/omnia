"""Overdue Guard's line on the settings overview (``status_summary``)."""

from __future__ import annotations

from omnia.core.language.i18n import tr
from omnia.plugins.grading.overdue_guard import OverdueGuardPlugin


def _line(values: dict) -> str:
    return tr(OverdueGuardPlugin().status_summary(values))


class TestTheLine:
    def test_it_says_when_it_caps_and_when_it_escalates(self):
        assert (
            _line({})
            == "Caps to Hard from 0.8× the interval late · Again when Hard would wait over "
            "7 days"
        )

    def test_an_escalation_switched_off_is_not_said(self):
        assert (
            _line({"force_again_after_days": 0})
            == "Caps to Hard from 0.8× the interval late"
        )
