"""One idea as a page reports it: read whole or refused, and what counts as its answer."""

from __future__ import annotations

import pytest

from omnia.plugins.samples.sample.shared_features.lesson_walk.marking import Idea
from omnia.plugins.samples.sample.shared_features.lesson_walk.marking.idea import (
    MAX_FORMS,
    MAX_IDEAS,
    MAX_TEXT,
)


class TestReadingTheIdeas:
    def test_what_the_page_says(self):
        (idea,) = Idea.parse_all(
            [
                {
                    "label": " Day ",
                    "answer": "Saturday",
                    "accepts": ["Sat", ""],
                    "options": [],
                    "loose": True,
                    "context": "Day: ___ morning",
                }
            ]
        )

        assert idea == Idea(
            "Day", "Saturday", ("Sat", ""), (), True, "Day: ___ morning"
        )
        assert idea.answers == ("Saturday", "Sat")

    def test_an_idea_with_no_label_is_called_by_its_place(self):
        ideas = Idea.parse_all([{"answer": "a"}, {"answer": "b"}])

        assert [idea.label for idea in ideas] == ["1", "2"]

    def test_an_idea_whose_answer_is_missing_is_still_asked(self):
        (idea,) = Idea.parse_all([{"label": "Day"}])

        assert idea.answers == ()

    @pytest.mark.parametrize(
        "reported",
        [
            None,
            [],
            "Saturday",
            ["Saturday"],
            [{"answer": 7}],
            [{"answer": "x" * (MAX_TEXT + 1)}],
            [{"answer": "a", "accepts": "Sat"}],
            [{"answer": "a", "options": [1, 2]}],
            [{"answer": "a", "options": ["o"] * (MAX_FORMS + 1)}],
            [{"answer": "a"}] * (MAX_IDEAS + 1),
        ],
    )
    def test_a_list_that_cannot_be_read_is_refused_whole(self, reported):
        assert Idea.parse_all(reported) is None


class TestWhichOptionIsTheAnswer:
    def test_compared_by_its_words(self):
        idea = Idea("1", "NOT GIVEN", options=("TRUE", "FALSE", "Not  given"))

        assert idea.is_answer(2)
        assert not idea.is_answer(0)
        assert not idea.is_answer(None) and not idea.is_answer(3)
