"""A card template's own quiz score, turned into a grade."""

from __future__ import annotations

import pytest

from omnia.plugins.word_mastery.grading import ScoreGrader, TemplateScore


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

    @pytest.mark.parametrize(
        "args",
        [
            ["x", "4", "10"],  # not a number
            ["5", "4", "10"],  # more right than asked
            ["0", "0", "10"],  # nothing asked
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

    def test_zero_slow_ms_ignores_speed(self):
        assert ScoreGrader(slow_ms=0).ease_for(TemplateScore(1, 1, 99_999)) == 3


class TestSlowAnswerDefault:
    """A minute by default: a quiz with several blanks, some with several right answers, took
    longer than the old 12 seconds to answer correctly, and was graded Hard for it."""

    def test_the_default_is_a_minute(self):
        from omnia.plugins.word_mastery.config import WordMasterySettings

        assert ScoreGrader().slow_ms == 60_000
        assert WordMasterySettings().slow_answer_ms == 60_000

    def test_an_all_correct_quiz_under_a_minute_is_good(self):
        assert ScoreGrader().ease_for(TemplateScore(4, 4, 45_000)) == 3
        assert ScoreGrader().ease_for(TemplateScore(4, 4, 61_000)) == 2

    def test_a_stored_value_is_kept(self):
        # ADR-010: a new default never rewrites what a learner already saved.
        from omnia.plugins.word_mastery.config import WordMasterySettings

        assert WordMasterySettings(slow_answer_ms=12_000).slow_answer_ms == 12_000
