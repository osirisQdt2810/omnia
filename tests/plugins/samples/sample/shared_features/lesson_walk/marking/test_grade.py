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

        label, ease = mark.grade()
        assert (label, int(ease), ease.source) == ("“Day”", 1, GradeSource.TYPED)
        assert mark.line() == "Name Good · Day Again · Time Easy → Again"

    def test_waits_for_the_last_one(self):
        mark = _mark(3, 1)

        assert mark.grade() is None and not mark.over
        assert mark.line() == "Name Good · Day Again"

    def test_an_idea_nothing_graded_is_left_out(self):
        mark = _mark(3, None, 2)

        assert mark.grade()[0] == "“Time”"
        assert mark.line() == "Name Good · Day ✓ · Time Hard → Hard"

    def test_with_nothing_graded_the_press_stands(self):
        mark = _mark(None, None, None, right=False)

        assert mark.over and mark.grade() is None
        assert mark.line() == "Name ✗ · Day ✗ · Time ✗"


class TestTurnedOverEarly:
    def test_what_was_not_answered_counts_as_again(self):
        mark = _mark(3, close=True)

        label, ease = mark.grade()
        assert (label, int(ease), ease.score) == ("“Day”", 1, 0.0)
        assert mark.line() == "Name Good · Day Again · Time Again → Again"

    def test_but_not_when_nothing_was_graded(self):
        assert _mark(None, close=True).grade() is None
        assert _mark(close=True).grade() is None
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

        assert mark.grade() is None and mark.waits
        assert mark.line() == f"Name Good · Day not graded · Time {name}"

    def test_beside_again_nothing_can_be_lower(self):
        mark = self._walk(3, None, 1)

        assert mark.grade()[0] == "“Time”" and int(mark.grade()[1]) == 1
        assert not mark.waits

    def test_with_nothing_ticked_at_all_it_waits_too(self):
        assert self._walk(None, None, None).waits
        assert not self._walk(None, None).waits, "the lesson is not over"

    def test_turned_over_early_beside_a_graded_one_is_still_again(self):
        mark = self._walk(3, None, close=True)

        assert int(mark.grade()[1]) == 1 and mark.grade()[0] == "“Time”"


class TestGradedAnotherWay:
    @staticmethod
    def _mark(
        by: str,
        *grades: int,
        close: bool = False,
        bands=None,
        ideas=("Name", "Day", "Time"),
    ) -> LessonMark:
        walk = LessonWalk(7, 3)
        walk.grade_by = by
        walk.begin([Idea(name, "a") for name in ideas])
        for index, ease in enumerate(grades):
            graded = MeasuredEase(ease, ease / 4, GradeSource.TYPED)
            walk.record(IdeaMark(index, ease > 1, graded=graded))
        if close:
            walk.close()
        return LessonMark(walk, bands or TestGradedAnotherWay._bands)

    @staticmethod
    def _bands(share: float) -> MeasuredEase:
        ease = 4 if share == 1 else 3 if share >= 0.85 else 2 if share >= 0.6 else 1
        return MeasuredEase(ease, share, GradeSource.TYPED)

    @pytest.mark.parametrize(
        ("by", "ease"), [("lowest", 1), ("average", 3), ("share", 2)]
    )
    def test_the_same_answers_grade_the_card_otherwise(self, by, ease):
        mark = self._mark(by, 1, 4, 4)

        assert int(mark.grade().ease) == ease
        assert mark.told()["by"] == by

    def test_half_way_between_two_grades_is_the_lower_one(self):
        two = ("Name", "Day")
        assert int(self._mark("average", 3, 2, ideas=two).grade().ease) == 2
        assert int(self._mark("average", 4, 3, ideas=two).grade().ease) == 3

    def test_an_average_nearer_the_upper_grade_is_the_upper_one(self):
        assert int(self._mark("average", 4, 3, 1).grade().ease) == 3

    @pytest.mark.parametrize(("by", "ease"), [("average", 2), ("share", 1)])
    def test_what_was_not_reached_counts_as_missed(self, by, ease):
        assert int(self._mark(by, 4, close=True).grade().ease) == ease

    def test_the_words_of_every_line_count_together(self):
        walk = LessonWalk(7, 3)
        walk.grade_by = "words"
        walk.begin(
            [
                Idea("A", "one two three", by_words=True, of=2),
                Idea("B", "a b c d", by_words=True),
                Idea("C", "x"),
            ]
        )
        walk.record(self._line(0, 1, 2))
        walk.record(self._line(1, 4, 4))
        walk.record(IdeaMark(2, True))
        found = LessonMark(walk, self._bands).grade()

        assert (found.named.format(), int(found.ease)) == ("6 of 7 words right", 3)

    def test_the_words_of_a_line_not_reached_are_missed(self):
        walk = LessonWalk(7, 3)
        walk.grade_by = "words"
        walk.begin(
            [
                Idea("A", "one two three", by_words=True, of=2),
                Idea("B", "a b c d", by_words=True),
            ]
        )
        walk.record(self._line(0, 2, 2))
        walk.close()
        found = LessonMark(walk, self._bands).grade()

        assert found.ease.score == pytest.approx(2 / 6)

    @staticmethod
    def _line(index: int, got: int, of: int) -> IdeaMark:
        graded = MeasuredEase(3, got / of, GradeSource.TYPED)
        return IdeaMark(index, got == of, graded=graded, words=(got, of))

    def test_the_share_with_nothing_to_grade_it_leaves_the_press(self):
        assert self._mark("share", 1, 4, 4, bands=lambda _share: None).grade() is None

    @pytest.mark.parametrize("by", ["average", "share", "words"])
    def test_an_answer_not_ticked_yet_keeps_it_the_learners(self, by):
        walk = LessonWalk(7, 3)
        walk.grade_by = by
        walk.begin([Idea("Name", "a"), Idea("Day", "a")])
        walk.record(IdeaMark(0, True, graded=MeasuredEase(1, 0.0, GradeSource.TYPED)))
        walk.record(IdeaMark(1, False, checked=True, own=True))
        mark = LessonMark(walk, self._bands)

        assert mark.grade() is None and mark.waits
