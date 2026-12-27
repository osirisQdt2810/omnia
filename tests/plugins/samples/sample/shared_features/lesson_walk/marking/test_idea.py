"""One idea as a page reports it: read whole or refused, and what counts as its answer."""

from __future__ import annotations

from typing import ClassVar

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


class TestAnAnswerInTheLearnersOwnWords:
    _FREE: ClassVar[dict] = {
        "label": "Music",
        "free": True,
        "question": "What music do you like?",
        "role": "Part 1",
        "checks": ["Answers first", "Adds a detail"],
    }

    def test_it_has_a_question_and_checks_and_no_key(self):
        idea = Idea.parse(self._FREE, 0)

        assert idea.free and not idea.by_words and idea.answers == ()
        assert (idea.question, idea.role) == ("What music do you like?", "Part 1")
        assert idea.checks == ("Answers first", "Adds a detail")

    @pytest.mark.parametrize("checks", [[], None, ["x"] * 9, "one", [1]])
    def test_without_a_few_checks_it_cannot_be_read(self, checks):
        assert Idea.parse({**self._FREE, "checks": checks}, 0) is None

    def test_said_again_needs_the_words_to_say(self):
        said = {"label": "1", "words": True, "answer": "It is mine."}

        assert Idea.parse(said, 0).by_words
        assert Idea.parse(said, 0).words == 3
        assert Idea.parse({**said, "of": 2}, 0).words == 2
        assert Idea.parse({**said, "of": "2"}, 0).words == 3
        assert Idea.parse({**said, "words": False, "of": 2}, 0).words == 1
        assert not Idea.parse({**said, "answer": ""}, 0).by_words

    def test_a_long_spoken_answer_fits(self):
        assert Idea.parse({"answer": "word " * 400, "words": True}, 0) is not None


def _one(**more) -> Idea:
    (idea,) = Idea.parse_all([{"label": "1", **more}])
    return idea


class TestAValue:
    """A quiz's typed question: one number, said in words or typed."""

    _RATE: ClassVar[dict] = {
        "kind": "number",
        "answer": "0.84",
        "accepts": ["42/50", "84%"],
        "near": 0.001,
    }

    @pytest.mark.parametrize(
        ("heard", "reads", "right"),
        [
            ("zero point eight four", "0.84", True),
            ("The answer is 0.8405.", "0.8405", True),
            ("42/50", "42/50", True),
            ("zero point eight", "0.8", False),
            ("I don't know", "", False),
            ("", "", False),
        ],
    )
    def test_said_aloud(self, heard, reads, right):
        assert _one(**self._RATE).said(heard) == (reads, right)

    @pytest.mark.parametrize(
        ("key", "heard"),
        [("2600000", "2,600,000"), ("1e-2", "0.01"), ("1/4", "a quarter")],
    )
    def test_the_key_as_a_note_writes_it(self, key, heard):
        assert _one(kind="number", answer=key).said(heard)[1]


class TestAnOrder:
    _LINES: ClassVar[dict] = {
        "kind": "order",
        "options": ["Close it", "Open it", "Read it"],
        "answer": "2 3 1",
    }

    @pytest.mark.parametrize(
        ("heard", "reads", "right"),
        [
            ("two, three, one", "2 3 1", True),
            ("one two three", "1 2 3", False),
            ("I don't know", "", False),
        ],
    )
    def test_said_by_the_places_of_the_lines(self, heard, reads, right):
        assert _one(**self._LINES).said(heard) == (reads, right)

    def test_told_in_the_words_of_its_lines(self):
        idea = _one(**self._LINES)

        assert idea.in_words("2 3 1") == "Open it, then Read it, then Close it"
        assert idea.in_words("2 9") == "2 9"


@pytest.mark.parametrize(
    "more",
    [
        {"kind": "song", "answer": "a"},
        {"kind": "number"},
        {"kind": "order", "answer": "1", "options": ["one"]},
        {"kind": "number", "answer": "1", "near": "a lot"},
        {"kind": "number", "answer": "1", "near": True},
    ],
)
def test_a_kind_that_cannot_be_asked_is_refused(more):
    assert Idea.parse_all([{"label": "1", **more}]) is None
