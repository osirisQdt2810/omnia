"""The learner's time against the original's, and pauses it does not have."""

from __future__ import annotations

import pytest

from omnia.plugins.samples.sample.movie_listening.shadowing.measuring import (
    Pause,
    SpokenLine,
    TakeResult,
)
from tests.plugins.samples.sample.movie_listening.shadowing.takes import LINE, said

_ALL = "Theo, the boat takes two bags."


def _pace(text: str = _ALL, **times):
    return TakeResult(LINE, said(text, **times)).pace


class TestTheTime:
    @pytest.mark.parametrize(
        ("step", "share"), [(0.5, 1.0), (0.57, 1.0), (1.0, 0.0), (0.25, 0.588)]
    )
    def test_near_the_original_is_all_of_it_and_twice_it_is_none(self, step, share):
        assert _pace(step=step).share == pytest.approx(share, abs=0.01)

    def test_only_between_the_first_and_the_last_word_heard(self):
        pace = _pace("boat takes two", step=0.5)

        assert (pace.mine, pace.theirs) == (1.0, 1.0)


class TestPauses:
    def test_a_stop_the_original_has_not_is_a_pause_and_not_slow_speech_too(self):
        pace = _pace(starts=[1, 1.5, 2, 3.2, 3.7, 4.2])

        assert pace.pauses == (Pause(3, 0.7),)
        assert pace.ratio == pytest.approx(1.0)
        assert pace.share == pytest.approx(0.8)

    def test_not_after_a_comma_nor_where_a_word_was_missed(self):
        assert _pace(starts=[1, 2.6, 3.1, 3.6, 4.1, 4.6]).pauses == ()
        missed = said("Theo the takes two bags", starts=[1, 1.5, 3.5, 4.0, 4.5])
        assert TakeResult(LINE, missed).pace.pauses == ()

    def test_slow_speech_is_no_row_of_pauses(self):
        assert _pace(step=0.95).pauses == ()

    def test_one_silence_that_shows_at_two_words_is_one(self):
        pace = _pace(starts=[1, 1.5, 2, 3.2, 4.2, 4.7])

        assert pace.pauses == (Pause(3, 0.7),)


class TestWhatCannotBeTold:
    def test_no_times_on_either_side_or_hardly_a_word(self):
        plain = SpokenLine(LINE.words)

        assert TakeResult(plain, said(_ALL)).pace is None
        assert _pace("Theo the") is None
        untimed = tuple(type(w)(w.text) for w in said(_ALL))
        assert TakeResult(LINE, untimed).pace is None
