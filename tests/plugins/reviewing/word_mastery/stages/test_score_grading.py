"""A card template's own quiz score, turned into a grade."""

from __future__ import annotations

import pytest

from omnia.plugins.reviewing.word_mastery.stages.grading import (
    ChoicePick,
    ScoreGrader,
    TemplateScore,
)


class TestTemplateScore:
    def test_parses_the_compact_message_args(self):
        assert TemplateScore.parse({"args": ["3", "4", "5200"]}) == TemplateScore(
            3, 4, 5200
        )

    def test_parses_the_json_form(self):
        data = {"correct": 1, "total": 1, "elapsed_ms": 800}
        assert TemplateScore.parse(data) == TemplateScore(1, 1, 800)

    def test_parses_an_optional_card_id(self):
        assert TemplateScore.parse({"args": ["3", "4", "5200", "77"]}) == TemplateScore(
            3, 4, 5200, 77
        )
        data = {"correct": 1, "total": 1, "elapsed_ms": 0, "card_id": 77}
        assert TemplateScore.parse(data) == TemplateScore(1, 1, 0, 77)

    def test_refuses_a_card_id_that_is_not_a_number(self):
        assert TemplateScore.parse({"args": ["1", "1", "0", "abc"]}) is None

    def test_elapsed_is_optional(self):
        assert TemplateScore.parse({"args": ["2", "2"]}) == TemplateScore(2, 2, 0)

    def test_nothing_asked_is_a_report_that_asked_nothing(self):
        # A hint round says so with 0 of 0, so the label stops waiting for a quiz.
        score = TemplateScore.parse({"args": ["0", "0", "0", "77"]})

        assert score == TemplateScore(0, 0, 0, 77)
        assert score.asked is False
        assert TemplateScore(0, 1, 0).asked is True

    @pytest.mark.parametrize(
        "args",
        [
            ["x", "4", "10"],  # not a number
            ["5", "4", "10"],  # more right than asked
            ["1", "0", "10"],  # right answers to nothing asked
            ["1", "2", "-5"],  # negative time
            ["1"],  # too short
            [],
        ],
    )
    def test_refuses_what_is_not_a_score(self, args):
        assert TemplateScore.parse({"args": args}) is None

    def test_refuses_an_empty_payload(self):
        assert TemplateScore.parse({}) is None


class TestScoreGrader:
    grader = ScoreGrader(slow_ms=12_000)

    @pytest.mark.parametrize(
        ("score", "ease"),
        [
            (TemplateScore(4, 4, 3_000), 3),  # all right, quick: Good
            (TemplateScore(4, 4, 15_000), 2),  # all right, slow: Hard
            (TemplateScore(2, 4, 3_000), 2),  # partly right: Hard
            (TemplateScore(0, 4, 3_000), 1),  # nothing right: Again
        ],
    )
    def test_grades(self, score, ease):
        assert self.grader.ease_for(score) == ease

    def test_nothing_asked_has_no_grade(self):
        assert self.grader.ease_for(TemplateScore(0, 0, 3_000)) is None

    def test_zero_slow_ms_ignores_speed(self):
        assert ScoreGrader(slow_ms=0).ease_for(TemplateScore(1, 1, 99_999)) == 3


class TestSlowAnswerDefault:
    """A minute by default: a quiz with several blanks, some with several right answers, took
    longer than the old 12 seconds to answer correctly, and was graded Hard for it."""

    def test_the_default_is_a_minute(self):
        from omnia.plugins.reviewing.word_mastery.config import WordMasterySettings

        assert ScoreGrader().slow_ms == 60_000
        assert WordMasterySettings().slow_answer_ms == 60_000

    def test_an_all_correct_quiz_under_a_minute_is_good(self):
        assert ScoreGrader().ease_for(TemplateScore(4, 4, 45_000)) == 3
        assert ScoreGrader().ease_for(TemplateScore(4, 4, 61_000)) == 2

    def test_a_stored_value_is_kept(self):
        # ADR-010: a new default never rewrites what a learner already saved.
        from omnia.plugins.reviewing.word_mastery.config import WordMasterySettings

        assert WordMasterySettings(slow_answer_ms=12_000).slow_answer_ms == 12_000


class TestScoreStatus:
    """What a template's quiz says about the card, for the grading-status label."""

    def test_a_template_that_reports_is_recognised(self):
        source = 'pycmd("omnia:word_mastery:score:" + right + ":" + asked)'
        assert TemplateScore.reported_by(source) is True
        assert TemplateScore.reported_by("{{Front}}") is False

    def test_a_card_whose_template_does_not_report_is_not_listed(self):
        assert (
            ScoreGrader().status("wm", "Memory Stages", None, reports_scores=False)
            is None
        )

    def test_waiting_for_the_quiz(self):
        status = ScoreGrader().status("wm", "Memory Stages", None, reports_scores=True)
        assert (status.label, status.state, status.applies) == (
            "Quiz",
            "waiting for a quiz answer",
            True,
        )

    def test_the_answer_side_waits_for_nothing(self):
        # The quiz is asked on the question side: turned over with no score, none is coming.
        status = ScoreGrader().status(
            "wm", "Memory Stages", None, reports_scores=True, answer_side=True
        )
        assert (status.label, status.state, status.applies) == (
            "Quiz",
            "no quiz score",
            False,
        )
        assert status.reason.endswith("the button you press decides.")

    def test_a_card_whose_template_does_not_report_is_not_listed_on_the_answer_side(
        self,
    ):
        assert (
            ScoreGrader().status(
                "wm", "Memory Stages", None, reports_scores=False, answer_side=True
            )
            is None
        )

    @pytest.mark.parametrize("answer_side", [False, True])
    def test_nothing_asked_leaves_the_grade_to_the_button(self, answer_side):
        status = ScoreGrader().status(
            "wm",
            "Memory Stages",
            TemplateScore(0, 0, 0),
            reports_scores=True,
            answer_side=answer_side,
        )
        assert (status.state, status.applies) == ("nothing to score", False)
        assert status.reason.endswith("the button you press decides.")

    def test_a_staged_score_is_the_measured_grade_on_either_side(self):
        status = ScoreGrader().status(
            "wm",
            "Memory Stages",
            TemplateScore(4, 4, 3000),
            reports_scores=True,
            answer_side=True,
        )
        assert (status.state, status.applies) == ("measured: Good", True)

    def test_a_staged_score_is_the_measured_grade(self):
        status = ScoreGrader().status(
            "wm", "Memory Stages", TemplateScore(2, 4, 3000), reports_scores=True
        )
        assert status.state == "measured: Hard"
        assert status.reason.startswith("2/4 right in 3.0 s;")

    def test_a_slow_perfect_answer_says_why_it_is_hard(self):
        status = ScoreGrader(slow_ms=12_000).status(
            "wm", "Memory Stages", TemplateScore(4, 4, 15_000), reports_scores=False
        )
        assert status.state == "measured: Hard"
        assert "4/4 right in 15.0 s, slower than 12 s;" in status.reason


class TestChoicePick:
    """A click is recognition, not recall: a plain grade (ADR-084, ADR-091)."""

    def test_right_is_good_and_wrong_is_again(self):
        assert ChoicePick(1, True).ease == 3
        assert ChoicePick(1, False).ease == 1

    def test_the_grade_is_a_plain_int(self):
        from omnia.core.reviewer.ease_pipeline import MeasuredEase

        assert not isinstance(ChoicePick(1, True).ease, MeasuredEase)
