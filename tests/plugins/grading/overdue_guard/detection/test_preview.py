"""Overdue Guard's grade path: the example card walked through the real rule (``preview.py``)."""

from __future__ import annotations

import pytest

from omnia.core.language import i18n
from omnia.core.reviewer.ease_pipeline import GradeSource
from omnia.plugins.grading.overdue_guard import OverdueGuardPlugin
from omnia.plugins.grading.overdue_guard.config import OverdueGuardSettings
from omnia.plugins.grading.overdue_guard.detection.preview import ExampleCard, GradePath


def _path(card: ExampleCard | None = None, **settings) -> dict:
    return GradePath(OverdueGuardSettings(**settings), card or ExampleCard()).payload()


class TestTheExampleCard:
    def test_it_starts_as_a_ten_day_card_nine_days_late_and_good(self):
        card = ExampleCard.of({})

        assert (card.interval, card.late, card.pressed) == (10.0, 9.0, 3)
        assert card.source is None  # a press

    @pytest.mark.parametrize(
        ("sent", "source"),
        [
            ("typed", GradeSource.TYPED),
            ("spoken", GradeSource.SPOKEN),
            ("choice", GradeSource.CHOICE),
            ("button", None),
            ("x", None),
            (85, None),
        ],
    )
    def test_the_answers_source_arrives_by_name(self, sent, source):
        assert ExampleCard.of({"source": sent}).source is source

    @pytest.mark.parametrize(
        "example",
        [{"interval": "ten", "late": None, "pressed": True}, {"interval": [1]}],
    )
    def test_a_value_it_cannot_read_keeps_its_default(self, example):
        card = ExampleCard.of(example)

        assert (card.interval, card.late, card.pressed) == (10.0, 9.0, 3)

    def test_its_values_are_kept_to_what_a_card_can_have(self):
        card = ExampleCard.of({"interval": 0, "late": -3, "pressed": 9})

        assert (card.interval, card.late, card.pressed) == (1.0, 0.0, 4)

    def test_hard_waits_a_fifth_longer_and_at_least_a_day_more(self):
        assert ExampleCard(interval=10).hard_days() == 12
        assert ExampleCard(interval=2).hard_days() == 3

    def test_again_waits_for_nothing_it_is_relearnt(self):
        assert ExampleCard().days_after(1) == 0


class TestThePath:
    def test_a_long_late_good_is_capped_then_escalated(self):
        path = _path(force_again_after_days=7)

        assert path["pressed"] == {"ease": 3, "name": "Good"}
        assert (path["cap"]["applies"], path["cap"]["name"]) == (True, "Hard")
        assert (path["escalate"]["applies"], path["escalate"]["name"]) == (
            True,
            "Again",
        )
        assert path["final"] == {"ease": 1, "name": "Again"}
        assert path["cap"]["note"] == (
            "9 days late is 0.9× the interval: overdue from 8 days."
        )
        assert path["escalate"]["note"] == (
            "Hard would still wait about 12 days: more than 7 days."
        )
        assert path["outcome"] == (
            "The card goes back to relearning instead of waiting about 36 days."
        )

    def test_with_force_again_off_hard_is_capped(self):
        path = _path()  # Force Again is off by default

        assert path["escalate"]["applies"] is False
        assert path["escalate"]["note"] == "Force Again off: Hard capped to 12 days."
        assert path["final"]["name"] == "Hard"
        assert (
            path["outcome"] == "The card waits about 12 days instead of about 36 days."
        )

    def test_the_cap_step_shortens_a_hard_that_would_wait_longer(self):
        # A 5-day ceiling: Anki's estimated 12 is shortened, but never below 10 + 1.
        path = _path(hard_cap_days=5)

        assert path["hard_cap"]["applies"] is True
        assert path["hard_cap"]["name"] == "Hard"
        assert path["hard_cap"]["note"] == (
            "Hard would wait about 12 days: capped to 11 days."
        )
        assert path["escalate"]["note"] == "Force Again off: Hard capped to 11 days."
        assert (
            path["outcome"] == "The card waits about 11 days instead of about 36 days."
        )

    def test_the_cap_step_leaves_a_hard_within_it(self):
        path = _path()

        assert path["hard_cap"]["applies"] is False
        assert path["hard_cap"]["note"] == (
            "Hard waits about 12 days: within the cap of 12 days."
        )

    def test_the_cap_step_is_only_for_a_late_hard(self):
        path = _path(ExampleCard(interval=10, late=2))

        assert path["hard_cap"]["applies"] is False
        assert path["hard_cap"]["note"] == "Only for a late card graded Hard."

    def test_a_press_is_not_a_measurement(self):
        path = _path()

        assert path["measure"]["applies"] is False
        assert path["measure"]["note"] == (
            "Nothing measured this answer: your press is the grade."
        )

    def test_a_trusted_measurement_stands(self):
        path = _path(ExampleCard(source=GradeSource.TYPED))

        assert path["measure"]["applies"] is True
        assert path["measure"]["note"] == "The grade was measured off a typed answer."
        assert path["cap"]["applies"] is False
        assert path["cap"]["note"] == (
            "9 days late: overdue, but a typed answer is a trusted answer: the grade "
            "stands."
        )
        assert path["final"]["name"] == "Good"
        assert path["outcome"] == (
            "The measured grade stands: the card waits about 36 days."
        )

    def test_an_untrusted_measurement_is_lowered_but_never_to_again(self):
        path = _path(ExampleCard(source=GradeSource.CHOICE), force_again_after_days=7)

        assert (path["cap"]["applies"], path["cap"]["name"]) == (True, "Hard")
        assert path["cap"]["note"] == (
            "9 days late: overdue, and a choice or quiz is not a trusted answer: Hard."
        )
        assert path["escalate"]["applies"] is False
        assert path["escalate"]["note"] == (
            "Only for a grade nothing measured: a measured grade never becomes Again."
        )
        assert path["final"]["name"] == "Hard"

    def test_the_ticks_are_the_settings_on_screen(self):
        path = _path(ExampleCard(source=GradeSource.CHOICE), trust_choice=True)

        assert path["final"]["name"] == "Good"

    def test_a_card_not_late_enough_keeps_the_press(self):
        path = _path(ExampleCard(interval=10, late=2))

        assert path["cap"]["applies"] is False
        assert path["cap"]["note"] == (
            "2 days late is 0.2× the interval: not overdue until 8 days."
        )
        assert path["escalate"]["note"] == (
            "Force Again off: Hard is never turned into Again."
        )
        assert path["final"]["name"] == "Good"
        assert path["outcome"].startswith("Your press stands")

    def test_again_is_never_changed(self):
        path = _path(ExampleCard(pressed=1))

        assert path["cap"]["note"] == "Again is never changed."
        assert path["final"]["name"] == "Again"
        assert path["outcome"] == "Your press stands: the card goes back to relearning."

    def test_the_estimate_shows_the_sums_with_this_cards_numbers(self):
        estimate = _path(ExampleCard(interval=10, late=20, pressed=3))["estimate"]

        assert "(10 + 20 / 2) × 2.5 ≈ 50 days" in estimate
        assert "= 12 days" in estimate
        assert "(10 + 20) × 2.5 × 1.3 ≈ 98 days" in estimate
        assert "Late Hard waits at most: 10 × 1.2, at least one day more" in estimate
        assert "FSRS" in estimate

    def test_the_estimate_shows_a_ceiling_in_days(self):
        estimate = _path(hard_cap_days=30)["estimate"]

        assert "10 × 1.2, at most 30 days and at least one day more" in estimate

    def test_a_fractional_day_count_reads_as_written(self):
        estimate = _path(ExampleCard(interval=10, late=2.5, pressed=3))["estimate"]

        assert "(10 + 2.5 / 2)" in estimate

    def test_it_reads_vietnamese_in_vietnamese(self):
        i18n.set_language("vi")

        assert _path()["escalate"]["note"] == (
            "Force Again tắt: Hard bị giới hạn ở 12 ngày."
        )
        assert _path(ExampleCard(interval=10, late=2))["hard_cap"]["note"] == (
            "Chỉ với thẻ trễ được chấm Hard."
        )


class TestThePluginsPreview:
    def test_it_draws_the_path_for_the_values_on_screen_and_the_example(self):
        answer = OverdueGuardPlugin().settings_preview(
            {"ratio": 1.0, "min_days": 2, "force_again_after_days": 7},
            {"interval": 10, "late": 9, "pressed": 4},
        )

        # 0.9× is under 1.0×: not overdue, so the Easy pressed stands.
        assert answer["cap"]["applies"] is False
        assert answer["final"] == {"ease": 4, "name": "Easy"}

    def test_values_it_cannot_read_are_refused(self):
        with pytest.raises(ValueError):
            OverdueGuardPlugin().settings_preview({"ratio": "soon"}, {})
