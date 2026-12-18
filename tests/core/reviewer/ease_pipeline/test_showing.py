"""One showing of a card: what an adjustment is declared for."""

from __future__ import annotations

from omnia.core.reviewer.ease_pipeline import Showing


class TestShowing:
    def test_a_card_is_read_by_id_and_review_count(self):
        class Card:
            id = 5
            reps = 3

        assert Showing.of(Card()) == Showing(5, 3)

    def test_a_card_without_them_reads_zero(self):
        assert Showing.of(object()) == Showing(0, 0)
