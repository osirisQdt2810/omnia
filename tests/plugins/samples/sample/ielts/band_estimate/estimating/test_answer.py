"""An exam answer: its words, when it is refused, and what is said of a short one."""

from __future__ import annotations

import pytest

from omnia.plugins.samples.sample.ielts.band_estimate.estimating.answer import (
    MAX_CHARS,
    ExamAnswer,
    SpokenTurn,
)


def _written(words: int, least: int = 250) -> ExamAnswer:
    return ExamAnswer(" ".join(["word"] * words), "Q", "", "", least)


def _spoken(*said: str) -> ExamAnswer:
    turns = tuple(SpokenTurn(i, 1, f"Q{i}?", text) for i, text in enumerate(said))
    return ExamAnswer.spoken(turns, "")


class TestWords:
    def test_only_what_holds_a_letter_or_a_digit_counts(self):
        assert ExamAnswer("Ferries – 3 of them … left", "", "", "", 1).words == 5

    def test_a_spoken_answer_joins_what_was_heard(self):
        answer = _spoken("I live here", "", "I do")
        assert answer.text == "I live here\nI do"
        assert answer.words == 5 and len(answer.turns) == 3


class TestRefusal:
    def test_half_the_words_asked_for_is_enough(self):
        assert _written(125).refusal() is None
        assert _written(75, least=150).refusal() is None

    @pytest.mark.parametrize(("words", "least"), [(124, 250), (74, 150)])
    def test_less_is_refused_with_both_numbers(self, words, least):
        why = str(_written(words, least).refusal())
        assert str(words) in why and str(least // 2) in why

    def test_nothing_written_and_nothing_heard_are_said_apart(self):
        assert "written" in str(_written(0).refusal())
        assert "heard" in str(_spoken("", "").refusal())

    def test_a_spoken_test_needs_eighty_words(self):
        assert _spoken("word " * 79).refusal() is not None
        assert _spoken("word " * 40, "word " * 40).refusal() is None

    def test_a_huge_answer_is_refused_not_cut(self):
        answer = ExamAnswer("word " * (MAX_CHARS // 5 + 1), "", "", "", 250)
        assert "Too long" in str(answer.refusal())


class TestShortfall:
    def test_only_under_the_tasks_length(self):
        assert "200 of 250" in str(_written(200).shortfall())
        assert _written(250).shortfall() is None
        assert _spoken("word").shortfall() is None
