"""The Choice section: a pick or a quiz turned into a score and a grade (ADR-094)."""

from __future__ import annotations

import pytest

from omnia.core.language import i18n
from omnia.core.reviewer.answer_events import CHOICE, QUIZ, AnswerEvent
from omnia.core.reviewer.ease_pipeline import GradeSource
from omnia.plugins.grading.answer_grading.config import AnswerGradingSettings
from omnia.plugins.grading.answer_grading.scoring.choice import (
    EASE_AGAIN,
    EASE_GOOD,
    EASE_HARD,
    ChoiceBands,
)


def _pick(right: bool, ms: int = 2000) -> AnswerEvent:
    return AnswerEvent(1, CHOICE, int(right), 1, ms)


class TestGrade:
    def test_a_right_pick_is_good(self):
        graded = ChoiceBands().grade(_pick(True))

        assert graded == EASE_GOOD and graded.score == 1.0
        assert graded.source is GradeSource.CHOICE

    def test_a_slow_right_pick_scores_75_and_is_hard(self):
        graded = ChoiceBands().grade(_pick(True, ms=12_000))

        assert graded == EASE_HARD and graded.score == pytest.approx(0.75)

    def test_a_wrong_pick_is_again(self):
        assert ChoiceBands().grade(_pick(False)) == EASE_AGAIN

    @pytest.mark.parametrize(
        ("correct", "ms", "score", "ease"),
        [
            (4, 30_000, 1.0, EASE_GOOD),  # 7.5 s a question
            (3, 35_000, 0.75, EASE_HARD),  # in time: the share alone
            (3, 50_000, 0.5625, EASE_HARD),  # over 4 × 10 s: minus 25 %
            (2, 50_000, 0.375, EASE_AGAIN),
        ],
    )
    def test_a_quiz_is_its_share_and_its_limit_is_per_question(
        self, correct, ms, score, ease
    ):
        graded = ChoiceBands().grade(AnswerEvent(1, QUIZ, correct, 4, ms))

        assert graded == ease and graded.score == pytest.approx(score)

    def test_nothing_asked_grades_nothing(self):
        assert ChoiceBands().grade(AnswerEvent(1, QUIZ, 0, 0, 0)) is None

    def test_never_slow_when_the_limit_is_off(self):
        bands = ChoiceBands(slow_seconds=0)

        assert bands.grade(_pick(True, ms=600_000)) == EASE_GOOD

    def test_never_easy(self):
        assert ChoiceBands(good_from=0.0).ease_for(1.0) == EASE_GOOD

    def test_a_hard_mark_above_the_good_mark_leaves_no_hard_band(self):
        bands = ChoiceBands(good_from=0.6, hard_from=0.9)

        assert bands.ease_for(0.7) == EASE_GOOD
        assert bands.ease_for(0.5) == EASE_AGAIN


class TestFromSettings:
    def test_it_reads_the_choice_fields(self):
        settings = AnswerGradingSettings(
            choice_good_from=0.9,
            choice_hard_from=0.4,
            choice_slow_seconds=5,
            choice_slow_penalty=0.5,
        )

        assert ChoiceBands.from_settings(settings) == ChoiceBands(0.9, 0.4, 5.0, 0.5)

    def test_a_settings_object_without_them_reads_the_defaults(self):
        assert ChoiceBands.from_settings(object()) == ChoiceBands()

    def test_a_note_types_own_marks_grade_its_cards(self):
        from omnia.core.components.config.note_types import NoteTypeSettings

        per_type = NoteTypeSettings(
            AnswerGradingSettings,
            {
                "note_type_overrides": {
                    "5": {"name": "Quiz", "values": {"choice_good_from": 1.0}}
                }
            },
        )

        own = ChoiceBands.from_settings(per_type.for_note_type(5))
        shared = ChoiceBands.from_settings(per_type.for_note_type(6))

        event = AnswerEvent(1, QUIZ, 9, 10, 1000)
        assert own.grade(event) == EASE_HARD and shared.grade(event) == EASE_GOOD


class TestTheSettingsTranslateAMarkOutOfOrder:
    def test_a_hard_mark_above_good_reads_as_good(self):
        settings = AnswerGradingSettings(choice_hard_from=0.9, choice_good_from=0.7)

        assert settings.choice_hard_from == 0.7


class TestStatus:
    def test_a_card_that_neither_reports_nor_was_answered_is_not_listed(self):
        assert (
            ChoiceBands().status("ag", "AG", None, reports=False, answer_side=False)
            is None
        )

    def test_a_quiz_card_waits_then_says_nothing_came(self):
        waiting = ChoiceBands().status(
            "ag", "AG", None, reports=True, answer_side=False
        )
        nothing = ChoiceBands().status("ag", "AG", None, reports=True, answer_side=True)

        assert waiting.state == "waiting for a quiz answer" and waiting.applies
        assert nothing.state == "no quiz score" and not nothing.applies

    def test_a_quiz_on_the_back_is_still_waited_for_on_the_back(self):
        # A checklist to untick or rubric rows to rate report from the back.
        back = ChoiceBands().status(
            "ag", "AG", None, reports=True, answer_side=True, back_reports=True
        )

        assert back.state == "waiting for a quiz answer" and back.applies
        assert "back runs its own quiz" in back.reason
        assert "the button you press decides" in back.reason

    def test_nothing_asked_leaves_the_press(self):
        status = ChoiceBands().status(
            "ag", "AG", AnswerEvent(1, QUIZ, 0, 0), reports=True, answer_side=True
        )

        assert status.state == "nothing to score" and not status.applies

    def test_a_pick_is_said_as_a_choice(self):
        status = ChoiceBands().status(
            "ag", "AG", _pick(True), reports=False, answer_side=False
        )

        assert (status.label, status.state) == ("Choice", "measured: Good")
        assert status.reason.startswith("1/1 right in 2.0 s")

    def test_a_slow_answer_says_its_slow_deduction(self):
        status = ChoiceBands().status(
            "ag", "AG", _pick(True, ms=12_000), reports=False, answer_side=False
        )

        assert status.state == "measured: Hard"
        assert "slower than 10 s: minus 25% (slow deduction) = 75%" in status.reason

    def test_a_quiz_is_said_as_a_quiz_in_vietnamese_too(self):
        i18n.set_language("vi")
        status = ChoiceBands().status(
            "ag", "AG", AnswerEvent(1, QUIZ, 3, 4, 5000), reports=True, answer_side=True
        )

        assert status.label == "Đố" and status.state == "đã đo: Hard"
