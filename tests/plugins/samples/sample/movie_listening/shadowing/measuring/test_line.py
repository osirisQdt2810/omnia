"""The line the page asks, read out of its message."""

from __future__ import annotations

import pytest

from omnia.plugins.samples.sample.movie_listening.shadowing.measuring import SpokenLine

_SENT = {
    "words": ["Come", "home."],
    "starts": [0, 0.4],
    "start": 0,
    "end": 1.2,
    "speed": 0.5,
}


class TestReading:
    def test_its_times_are_as_the_learner_heard_them(self):
        line = SpokenLine.of(_SENT)

        assert line is not None
        assert (line.text, line.starts, line.length) == ("Come home.", (0.0, 0.8), 2.4)

    @pytest.mark.parametrize("starts", [None, [], [0], [1, 0], ["x", 1]])
    def test_times_that_are_none_are_left_out(self, starts):
        line = SpokenLine.of({**_SENT, "starts": starts})

        assert line is not None
        assert line.starts == () or starts == ["x", 1]

    @pytest.mark.parametrize(
        "sent", [None, "x", {}, {"words": []}, {"words": ["a"] * 500}]
    )
    def test_what_is_no_line_is_none(self, sent):
        assert SpokenLine.of(sent) is None


class TestAWord:
    def test_the_marks_around_it(self):
        line = SpokenLine(("“Theo,”", "come", "home…"))

        assert line.bare(0) == "Theo"
        assert [line.stops_after(i) for i in range(3)] == [True, False, True]
