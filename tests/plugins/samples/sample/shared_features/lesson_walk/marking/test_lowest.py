"""The card's grade: the lowest graded idea's, and an unanswered one only beside a graded one."""

from __future__ import annotations

from typing import Optional

import pytest

from omnia.core.reviewer.ease_pipeline import GradeSource, MeasuredEase
from omnia.plugins.samples.sample.shared_features.lesson_walk.marking import (
    Idea,
    IdeaMark,
    LessonMark,
    LessonWalk,
)


def _mark(
    *grades: Optional[int], close: bool = False, right: bool = True
) -> LessonMark:
    """A walk of Name, Day and Time, its first ideas graded so (None: nothing graded it)."""
    walk = LessonWalk(7, 3)
    walk.begin([Idea(name, "a") for name in ("Name", "Day", "Time")])
    for index, ease in enumerate(grades):
        graded = (
            None if ease is None else MeasuredEase(ease, ease / 4, GradeSource.TYPED)
        )
        walk.record(IdeaMark(index, right, graded=graded))
    if close:
        walk.close()
    return LessonMark(walk)


class TestTheLowestIdea:
    def test_decides_the_card(self):
        mark = _mark(3, 1, 4)

        label, ease = mark.lowest()
        assert (label, int(ease), ease.source) == ("Day", 1, GradeSource.TYPED)
        assert mark.line() == "Name Good · Day Again · Time Easy → Again"

    def test_waits_for_the_last_one(self):
        mark = _mark(3, 1)

        assert mark.lowest() is None and not mark.over
        assert mark.line() == "Name Good · Day Again"

    def test_an_idea_nothing_graded_is_left_out(self):
        mark = _mark(3, None, 2)

        assert mark.lowest()[0] == "Time"
        assert mark.line() == "Name Good · Day ✓ · Time Hard → Hard"

    def test_with_nothing_graded_the_press_stands(self):
        mark = _mark(None, None, None, right=False)

        assert mark.over and mark.lowest() is None
        assert mark.line() == "Name ✗ · Day ✗ · Time ✗"


class TestTurnedOverEarly:
    def test_what_was_not_answered_counts_as_again(self):
        mark = _mark(3, close=True)

        label, ease = mark.lowest()
        assert (label, int(ease), ease.score) == ("Day", 1, 0.0)
        assert mark.line() == "Name Good · Day Again · Time Again → Again"

    def test_but_not_when_nothing_was_graded(self):
        assert _mark(None, close=True).lowest() is None
        assert _mark(close=True).lowest() is None
        assert _mark(None, close=True).line() == "Name ✓"


class TestAnAnswerNobodyHasTicked:
    @staticmethod
    def _walk(*grades: Optional[int], close: bool = False, pending: bool = False):
        """Graded answers, and None for one whose checks nobody has ticked."""
        walk = LessonWalk(7, 3)
        walk.begin([Idea(name, "a") for name in ("Name", "Day", "Time")])
        for index, ease in enumerate(grades):
            if ease is None:
                mark = IdeaMark(index, False, checked=True, pending=pending)
            else:
                graded = MeasuredEase(ease, ease / 4, GradeSource.CHOICE)
                mark = IdeaMark(index, True, graded=graded, checked=True, ticks=(True,))
            walk.record(mark)
        if close:
            walk.close()
        return LessonMark(walk)

    @pytest.mark.parametrize("pending", [False, True])
    @pytest.mark.parametrize(("low", "name"), [(3, "Good"), (2, "Hard")])
    def test_may_be_the_lowest_so_the_lesson_is_the_learners(self, pending, low, name):
        mark = self._walk(3, None, low, pending=pending)

        assert mark.lowest() is None and mark.waits
        assert mark.line() == f"Name Good · Day not graded · Time {name}"

    def test_beside_again_nothing_can_be_lower(self):
        mark = self._walk(3, None, 1)

        assert mark.lowest()[0] == "Time" and int(mark.lowest()[1]) == 1
        assert not mark.waits

    def test_with_nothing_ticked_at_all_it_waits_too(self):
        assert self._walk(None, None, None).waits
        assert not self._walk(None, None).waits, "the lesson is not over"

    def test_turned_over_early_beside_a_graded_one_is_still_again(self):
        mark = self._walk(3, None, close=True)

        assert int(mark.lowest()[1]) == 1 and mark.lowest()[0] == "Time"
