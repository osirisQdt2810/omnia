"""All of a take: the overall number, the one advice, and what the page is told."""

from __future__ import annotations

import json

import pytest

from omnia.plugins.samples.sample.movie_listening.shadowing.measuring import (
    SpokenLine,
    TakeResult,
)
from tests.plugins.samples.sample.movie_listening.shadowing.measuring.test_sounds import (
    check,
)
from tests.plugins.samples.sample.movie_listening.shadowing.takes import LINE, said

_ALL = "Theo, the boat takes two bags."


def _told(text: str = _ALL, found=None, line: SpokenLine = LINE, **times) -> dict:
    return TakeResult(line, said(text, **times), found).payload()


class TestOverall:
    def test_it_is_the_average_of_what_was_measured(self):
        told = _told(found=check(Theo=("sub", "θ", "t"), two=("sub", "t", "s")))

        assert told["completeness"] == {"share": 1.0, "got": 6, "of": 6}
        assert told["overall"] == pytest.approx((1 + 10 / 12 + 1) / 3, abs=0.001)

    def test_never_more_than_completeness(self):
        told = _told("Theo the boat", found=check())

        assert told["overall"] == told["completeness"]["share"] == 0.5

    @pytest.mark.parametrize(
        ("counts", "overall"), [(1.0, 0.5), (0.5, 2 / 3), (0, 1.0)]
    )
    def test_pace_counts_as_much_as_the_learner_wants(self, counts, overall):
        twice_as_slow = said(_ALL, step=1.0)

        result = TakeResult(LINE, twice_as_slow, pace_counts=counts)

        assert result.overall == pytest.approx(overall)
        assert result.payload()["pace"]["share"] == 0, "shown whatever it counts"

    def test_nothing_of_the_line_is_nothing(self):
        assert _told("good morning")["overall"] == 0

    def test_it_can_be_sent_to_a_page(self):
        told = json.loads(json.dumps(_told(found=check(Theo=("sub", "θ", "t")))))

        assert told["sounds"]["slips"] == [[0, "θ", "t"]]
        assert told["ok"] == [True] * 6 and told["said"][0] == [1.0, 1.3]
        assert _told()["sounds"] is None


class TestTheAdvice:
    @pytest.mark.parametrize(
        ("take", "part", "words"),
        [
            ({}, "", "Nothing to fix"),
            (
                {"text": "Theo the boat takes two"},
                "completeness",
                "“bags” was not heard",
            ),
            (
                {"text": "Theo the boat bags"},
                "completeness",
                "“takes two” was not heard",
            ),
            ({"text": "bags"}, "completeness", "Most of the line was not heard"),
            (
                {"starts": [1, 1.5, 2, 3.2, 3.7, 4.2]},
                "pace",
                "You stopped 0.7 s before “takes”. Say “the boat takes two” in one go.",
            ),
            ({"step": 0.75}, "pace", "Slower than the actor"),
            ({"step": 0.25}, "pace", "Faster than the actor"),
        ],
    )
    def test_it_is_about_the_part_furthest_behind(self, take, part, words):
        told = _told(**take)

        assert told["part"] == part and told["advice"].startswith(words)

    def test_a_sound_heard_as_another_or_not_at_all(self):
        slips = dict.fromkeys(("Theo", "two"), ("sub", "θ", "t"))

        assert _told(found=check(**slips))["advice"] == "“Theo”: /θ/ sounded like /t/."
        gone = dict.fromkeys(("Theo", "two"), ("miss", "θ", ""))
        assert _told(found=check(**gone))["advice"] == "“Theo”: /θ/ was not heard."
