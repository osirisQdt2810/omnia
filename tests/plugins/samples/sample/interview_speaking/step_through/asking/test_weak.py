"""The parts' last scores on the card, and the weakest one (:class:`WeakParts`)."""

from __future__ import annotations

import pytest

from omnia.plugins.samples.sample.interview_speaking.step_through.asking import (
    KEY,
    WeakParts,
)


class TestWeakParts:
    def test_scores_round_trip_in_tenths(self):
        value = WeakParts.encode([1.0, 0.84, None, 0.0])

        assert value == "10,8,-,0"
        assert WeakParts.decode(value) == (1.0, 0.8, None, 0.0)

    @pytest.mark.parametrize("value", [None, 3, "", "x,1", "11", "1,-2"])
    def test_anything_else_reads_as_nothing(self, value):
        assert WeakParts.decode(value) == ()

    def test_the_lowest_score_under_ok_is_the_weakest(self):
        assert WeakParts.weakest({KEY: "10,5,3,3"}, 4) == 2

    def test_no_weak_part_or_another_count_is_none(self):
        assert WeakParts.weakest({KEY: "10,9,8"}, 3) is None
        assert WeakParts.weakest({KEY: "10,3"}, 3) is None
        assert WeakParts.weakest({}, 3) is None
