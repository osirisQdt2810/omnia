"""An order said aloud: every line once, in English or Vietnamese."""

from __future__ import annotations

import pytest

from omnia.core.reviewer.voice_input.spoken.order import SpokenOrder


class TestAWholeOrder:
    @pytest.mark.parametrize(
        "said",
        [
            "three one two",
            "3, 1, 2",
            "312",
            "C A B",
            "three then one then two",
            "number three, number one, number two",
            # As a recogniser writes it: a filler, "two" as "to", a sign-off.
            "Uh, 3, 1, to. Thank you.",
        ],
    )
    def test_in_english(self, said):
        assert SpokenOrder("en").sequence(said, 3) == [2, 0, 1]

    @pytest.mark.parametrize(
        "said", ["ba một hai", "ba rồi một rồi hai", "câu ba, câu một, câu hai"]
    )
    def test_in_vietnamese(self, said):
        assert SpokenOrder("vi").sequence(said, 3) == [2, 0, 1]

    def test_ten_lines_and_more_are_said_one_number_at_a_time(self):
        order = " ".join(str(n) for n in [10, 9, 8, 7, 6, 5, 4, 3, 2, 1])

        assert SpokenOrder("en").sequence(order, 10) == list(range(9, -1, -1))


class TestNotAnOrder:
    @pytest.mark.parametrize(
        "said", ["three one", "three one one", "four one two", "three one banana", ""]
    )
    def test_a_partial_or_wrong_order_is_not_understood(self, said):
        assert SpokenOrder("en").sequence(said, 3) is None
