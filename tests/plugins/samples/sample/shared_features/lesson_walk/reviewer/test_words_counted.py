"""A line written word by word: its card knows which words count, and the lesson adds them up."""

# ruff: noqa: F811  (the fixture is a neighbour test's)
from __future__ import annotations

import pytest

from omnia.core.reviewer.ease_pipeline import GradeSource, MeasuredEase
from tests.plugins.samples.sample.shared_features.lesson_walk.reviewer.test_walker import (  # noqa: F401
    env,
)

_LINES = [
    {"label": "A", "answer": "The boat is leaving.", "words": True, "of": 2},
    {"label": "B", "answer": "Two men are talking.", "words": True, "of": 4},
]


@pytest.fixture
def lines(env):
    def share(_card, part):
        ease = 3 if part >= 0.9 else 2 if part >= 0.7 else 1
        return MeasuredEase(ease, part, GradeSource.CHOICE)

    env.marks.share = share
    env.page.ideas = _LINES
    env.show()
    env.page.begin()
    return env


def _write(env, index, **more):
    return env.page.send("answer", index=index, right=False, **more)["mark"]


class TestWhatTheCardCounts:
    def test_grades_the_line_by_the_words_it_asked(self, lines):
        mark = _write(lines, 0, text="The boat is leaving.", got=1)

        assert (mark["right"], mark["percent"]) == (False, 50)

    def test_can_not_be_more_than_was_asked(self, lines):
        assert _write(lines, 0, text="", got=9)["percent"] == 100

    def test_without_it_the_whole_line_is_compared(self, lines):
        assert _write(lines, 1, text="Two men are walking.")["percent"] == 75

    def test_may_come_after_a_line_was_said(self, lines):
        _write(lines, 1, text="Two men are walking.")
        reply = lines.page.send("count", index=1, got=4)

        assert reply["mark"]["percent"] == 100
        assert not lines.page.send("count", index=0, got=1)["ok"]

    def test_of_an_answer_that_is_not_words_changes_nothing(self, env):
        env.show()
        env.page.begin()
        env.page.send("answer", index=0, text="Harlow", right=True)

        assert not env.page.send("count", index=0, got=1)["ok"]


class TestTheCard:
    def test_is_graded_by_all_its_words(self, lines):
        walk = lines.lesson.walk_of(lines.card)
        walk.grade_by = "words"
        _write(lines, 0, text="", got=1)
        _write(lines, 1, text="", got=4)
        graded = lines.lesson._grader.grade(lines.card, 3)

        assert (int(graded), round(graded.score, 2)) == (2, 0.83)
        assert "5 of 6 words" in lines.lesson._grader.describe(lines.card).reason
