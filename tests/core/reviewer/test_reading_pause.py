"""What acts on the card by itself waits while the learner reads something over it."""

from __future__ import annotations

from omnia.core.reviewer.reading_pause import ReadingPause


class TestHolding:
    def test_only_the_card_it_is_about_is_held(self):
        pause = ReadingPause()

        pause.hold("panel", 7)

        assert pause.held(7) and not pause.held(8) and not pause.held(None)

    def test_two_holders_never_cut_each_other_short(self):
        pause = ReadingPause()
        pause.hold("panel", 7)
        pause.hold("other", 7)

        pause.release("panel")
        assert pause.held(7)

        pause.release("other")
        assert not pause.held(7)

    def test_a_holders_next_card_ends_its_hold_on_the_last(self):
        pause = ReadingPause()
        pause.hold("panel", 7)

        pause.hold("panel", 8)

        assert pause.held(8) and not pause.held(7)


class TestBeingTold:
    def test_each_change_is_told_once_and_nothing_else(self):
        pause = ReadingPause()
        told: list[bool] = []
        pause.subscribe(told.append)

        pause.release("panel")
        pause.hold("panel", 7)
        pause.hold("panel", 7)
        pause.hold("other", 7)
        pause.release("panel")
        pause.release("other")

        assert told == [True, False]

    def test_after_unsubscribing_nothing_is_told(self):
        pause = ReadingPause()
        told: list[bool] = []
        unsubscribe = pause.subscribe(told.append)

        unsubscribe()
        unsubscribe()
        pause.hold("panel", 7)

        assert told == []

    def test_one_that_fails_does_not_keep_the_others_from_it(self):
        pause = ReadingPause()
        told: list[bool] = []

        def broken(_held: bool) -> None:
            raise RuntimeError("no")

        pause.subscribe(broken)
        pause.subscribe(told.append)

        pause.hold("panel", 7)

        assert told == [True] and pause.held(7)
