"""The cap applied after the answer is recorded (``scheduling/rescheduler.py``)."""

from __future__ import annotations

import pytest

from omnia.core.system import anki_compat
from omnia.plugins.grading.overdue_guard.scheduling import HardCap, HardRescheduler
from tests.conftest import FakeCard


@pytest.fixture
def moved(monkeypatch) -> list:
    """Every reschedule asked of Anki, as ``(card id, days)``."""
    calls: list = []
    monkeypatch.setattr(
        anki_compat,
        "reschedule_answered_card",
        lambda card_id, days: calls.append((card_id, days)),
    )
    return calls


def _answered(rescheduler: HardRescheduler, *, ease=2, ivl=30, cid=1, kind=2) -> None:
    """Anki reports the answer recorded: the card reloaded with its new interval."""
    rescheduler.on_answered(object(), FakeCard(id=cid, ivl=ivl, type=kind), ease)


class TestTheHook:
    def test_a_late_hard_scheduled_beyond_the_cap_is_moved_to_it(self, moved):
        rescheduler = HardRescheduler(HardCap(1.2))
        rescheduler.expect(1, 10)

        _answered(rescheduler, ivl=30)

        assert moved == [(1, 12)]

    def test_a_hard_within_the_cap_is_left_alone(self, moved):
        rescheduler = HardRescheduler(HardCap(1.2))
        rescheduler.expect(1, 10)

        _answered(rescheduler, ivl=12)

        assert moved == []

    @pytest.mark.parametrize("ease", [1, 3, 4])
    def test_only_a_final_hard_is_capped(self, moved, ease):
        rescheduler = HardRescheduler(HardCap(1.2))
        rescheduler.expect(1, 10)

        _answered(rescheduler, ease=ease)

        assert moved == []

    def test_nothing_expected_nothing_moved(self, moved):
        _answered(HardRescheduler(HardCap(1.2)))

        assert moved == []

    def test_an_answer_of_another_card_is_not_capped(self, moved):
        rescheduler = HardRescheduler(HardCap(1.2))
        rescheduler.expect(1, 10)

        _answered(rescheduler, cid=2)

        assert moved == []

    def test_a_card_back_in_its_learning_steps_is_not_capped(self, moved):
        rescheduler = HardRescheduler(HardCap(1.2))
        rescheduler.expect(1, 10)

        _answered(rescheduler, kind=3)

        assert moved == []

    def test_an_expectation_is_used_once(self, moved):
        rescheduler = HardRescheduler(HardCap(1.2))
        rescheduler.expect(1, 10)

        _answered(rescheduler)
        _answered(rescheduler)

        assert moved == [(1, 12)]

    def test_expecting_nothing_clears_an_earlier_card(self, moved):
        rescheduler = HardRescheduler(HardCap(1.2))
        rescheduler.expect(1, 10)
        rescheduler.expect(None, None)

        _answered(rescheduler)

        assert moved == []

    def test_a_failed_reschedule_is_logged_not_raised(self, monkeypatch):
        def broken(card_id, days):
            raise RuntimeError("backend")

        monkeypatch.setattr(anki_compat, "reschedule_answered_card", broken)
        rescheduler = HardRescheduler(HardCap(1.2))
        rescheduler.expect(1, 10)

        _answered(rescheduler)  # no raise: the review goes on


class TestInstalling:
    def test_install_listens_and_uninstall_stops_and_forgets(self, gui_hooks):
        rescheduler = HardRescheduler(HardCap(1.2))
        rescheduler.install()
        assert gui_hooks.reviewer_did_answer_card.count() == 1
        rescheduler.expect(1, 10)

        rescheduler.uninstall()

        assert gui_hooks.reviewer_did_answer_card.count() == 0
        assert rescheduler._expected is None
