"""The Quiz field, there and back, and what a learner may break in it (pure)."""

from __future__ import annotations

import dataclasses

import pytest

from omnia.plugins.samples.sample.movie_listening.scene.fields import (
    QuizRows,
    SceneQuestion,
)

_ASKED = SceneQuestion(
    "0:04.6",
    "Why does Theo keep the lamp?",
    "It was his father's.",
    ("It is new.", "He sold it.", "Nora asked him to."),
    "He says it himself.",
)


class TestTheField:
    def test_a_question_reads_back(self):
        assert QuizRows.read(QuizRows.write([_ASKED, _ASKED])) == [_ASKED, _ASKED]

    def test_a_question_without_a_reason_is_asked_too(self):
        plain = dataclasses.replace(_ASKED, why="")
        row = QuizRows.write([plain]).rsplit("|", 1)[0]

        assert QuizRows.read(row) == [plain]

    @pytest.mark.parametrize(
        "row",
        [
            "0:04.6 | Why? | right | wrong | wrong two",
            "0:04.6 | Why? | right | wrong | Wrong | other",
            "0:04.6 | Why? | right |  | wrong | other",
            " | Why? | right | one | two | three",
            "any words",
        ],
    )
    def test_a_row_that_cannot_be_asked_is_left_out(self, row):
        assert QuizRows.read(f"{row}<br>{QuizRows.write([_ASKED])}") == [_ASKED]
