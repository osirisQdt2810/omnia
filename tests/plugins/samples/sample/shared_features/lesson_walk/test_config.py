"""Idea by Idea's settings on a note type: today's behaviour by default, an unknown value too."""

from __future__ import annotations

import pytest

from omnia.plugins.samples.sample.shared_features.lesson_walk.config import (
    LessonWalkNoteType,
)


class TestTheOpening:
    @pytest.mark.parametrize(
        ("value", "new", "seen"),
        [
            ("always", True, True),
            ("first", True, False),
            ("never", False, False),
            ("sung", True, True),
        ],
    )
    def test_when_it_plays_by_itself(self, value, new, seen):
        entry = LessonWalkNoteType(opening=value)

        assert (entry.opens(0), entry.opens(4)) == (new, seen)

    def test_it_plays_every_time_unless_said_otherwise(self):
        assert LessonWalkNoteType().opens(9)


class TestWhatGradesTheCard:
    def test_the_lowest_idea_unless_said_otherwise(self):
        assert LessonWalkNoteType().grades_by == "lowest"
        assert LessonWalkNoteType(grade_by="a coin").grades_by == "lowest"
        assert LessonWalkNoteType(grade_by="share").grades_by == "share"
        assert LessonWalkNoteType(grade_by="words").grades_by == "words"


class TestTheShares:
    def test_the_page_is_told_only_those_that_are_set(self):
        assert LessonWalkNoteType().tuning() == {}
        set_ = LessonWalkNoteType(short_share=0.5, suggest_good_from=0.8)
        assert set_.tuning() == {"short": 0.5, "good": 0.8}
