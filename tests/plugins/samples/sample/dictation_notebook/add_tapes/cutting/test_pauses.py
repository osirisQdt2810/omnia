"""Lettered sentences found in a sound by its pauses."""

from __future__ import annotations

import pytest

from omnia.plugins.samples.sample.dictation_notebook.add_tapes.cutting import (
    PauseCutter,
)
from tests.plugins.samples.sample.movie_listening.add_film.fakes import levels

#: A letter, a pause, a sentence, a pause, twice.
_SPOKEN = [(1.0, 1.4), (2.0, 3.6), (4.4, 4.7), (5.4, 7.0)]


def _near(found, wanted):
    return (
        found is not None
        and [
            (pytest.approx(s, abs=0.06), pytest.approx(e, abs=0.06)) for s, e in wanted
        ]
        == found
    )


class TestSentences:
    def test_each_without_its_letter_and_with_its_margins(self):
        found = PauseCutter(levels(8, _SPOKEN)).sentences(2)
        assert _near(found, [(1.88, 3.75), (5.28, 7.15)])

    def test_an_announcement_before_them_is_left_out(self):
        spoken = [(0.1, 0.4), (0.8, 2.2), *[(s + 3, e + 3) for s, e in _SPOKEN]]
        found = PauseCutter(levels(11, spoken)).sentences(2)
        assert _near(found, [(4.88, 6.75), (8.28, 10.15)])

    def test_a_margin_never_reaches_a_neighbour(self):
        spoken = [(1.0, 1.4), (1.7, 3.0), (3.3, 3.6), (3.9, 5.0)]
        found = PauseCutter(levels(5, spoken)).sentences(2)
        assert _near(found, [(1.58, 3.15), (3.78, 5.0)])

    def test_a_noisy_sound(self):
        found = PauseCutter(levels(8, _SPOKEN, loud=-15, quiet=-43)).sentences(2)
        assert _near(found, [(1.88, 3.75), (5.28, 7.15)])

    def test_a_click_is_no_letter(self):
        found = PauseCutter(levels(8, [(0.2, 0.24), *_SPOKEN])).sentences(2)
        assert _near(found, [(1.88, 3.75), (5.28, 7.15)])

    @pytest.mark.parametrize(
        "spoken",
        [[], _SPOKEN[:3], [(1.0, 7.0)], [(1.0, 2.5), (3.0, 4.6), *_SPOKEN[2:]]],
    )
    def test_none_when_they_are_not_to_be_told(self, spoken):
        assert PauseCutter(levels(8, spoken)).sentences(2) is None
