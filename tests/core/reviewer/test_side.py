"""Tests for ``core/reviewer/side``: the two reviewer sides and how an unknown one reads."""

from __future__ import annotations

from omnia.core.reviewer.side import ANSWER, QUESTION, SIDES, normalize_side


class TestSides:
    def test_the_words_are_the_reviewers_own(self):
        assert (QUESTION, ANSWER) == ("question", "answer")
        assert SIDES == (QUESTION, ANSWER)

    def test_a_known_side_is_kept(self):
        assert normalize_side(ANSWER) == ANSWER

    def test_anything_else_reads_as_the_question_side(self):
        for value in ("transition", "", None, ["answer"]):
            assert normalize_side(value) == QUESTION
