"""A card's answer to "nothing was heard", read from its stored setup."""

from __future__ import annotations

import pytest

from omnia.plugins.reviewing.voice_answer.cards.nothing_heard import (
    SHOW,
    STAY,
    NothingHeard,
)


class TestOf:
    def test_no_setup_shows_the_answer(self):
        assert NothingHeard.of({}) == NothingHeard(SHOW)

    def test_stay_is_read(self):
        assert NothingHeard.of({"on_silence": STAY}) == NothingHeard(STAY)

    @pytest.mark.parametrize("stored", ["listen_again", 3, None])
    def test_an_unknown_choice_shows_the_answer(self, stored):
        assert NothingHeard.of({"on_silence": stored}).choice == SHOW


class TestWhatItDoes:
    def test_only_show_flips(self):
        assert (NothingHeard(SHOW).flips, NothingHeard(STAY).flips) == (True, False)
