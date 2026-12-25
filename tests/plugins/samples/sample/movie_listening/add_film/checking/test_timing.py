from __future__ import annotations

import pytest

from omnia.plugins.samples.sample.movie_listening.add_film.checking import (
    SubtitleTiming,
    TimeFit,
)
from omnia.plugins.samples.sample.movie_listening.add_film.hearing import SpokenWord
from tests.plugins.samples.sample.movie_listening.add_film.fakes import line

_ORDS = [
    "red",
    "blue",
    "green",
    "black",
    "white",
    "brown",
    "pink",
    "grey",
    "gold",
    "teal",
]


def _film():
    """A line every ten seconds for ten minutes, no two alike."""
    return [
        line(
            n * 10,
            n * 10 + 3,
            f"the {_ORDS[n % 10]} door number {n} opened for {_ORDS[n // 10]} men",
        )
        for n in range(60)
    ]


def _heard(timing, written, film):
    """What a model hears of ``film`` in the stretches chosen from ``written``."""
    heard = []
    for piece in timing.stretches(written, 600):
        heard.append(
            [
                SpokenWord(word, at, at + 0.2)
                for one in film
                for n, word in enumerate(one.words)
                for at in (one.start + (one.end - one.start) * n / len(one.words),)
                if piece.start <= at < piece.end
            ]
        )
    return heard


def _fit(offset, rate=1.0):
    timing, film = SubtitleTiming(), _film()
    written = [one.moved(offset, rate) for one in film]
    return timing.fit(written, _heard(timing, written, film)), written, film


class TestFit:
    def test_a_subtitle_in_step_is_left_alone(self):
        fit, _written, _film_lines = _fit(0)

        assert fit.sure and not fit.needed

    @pytest.mark.parametrize("offset", [1.4, 12.0, 45.0])
    def test_a_shift_is_found_and_undone(self, offset):
        fit, written, film = _fit(offset)

        assert fit.offset == pytest.approx(-offset, abs=0.1) and fit.rate == 1
        assert fit.apply(written)[30].start == pytest.approx(film[30].start, abs=0.2)

    def test_another_frame_rate_is_found_and_undone(self):
        fit, written, film = _fit(0, 25 / 23.976)

        assert fit.needed and fit.rate == pytest.approx(23.976 / 25, abs=0.001)
        assert fit.apply(written)[50].start == pytest.approx(film[50].start, abs=0.5)

    def test_another_film_is_not_guessed_at(self):
        timing = SubtitleTiming()
        other = [line(n * 10, n * 10 + 3, "nothing to do with it") for n in range(60)]

        fit = timing.fit(other, _heard(timing, other, _film()))

        assert fit == TimeFit() and not fit.needed

    def test_nothing_heard_says_nothing(self):
        assert not SubtitleTiming().fit(_film(), [[], []]).sure

    def test_no_stretch_at_all_says_nothing(self):
        assert SubtitleTiming().fit(_film(), []) == TimeFit()


class TestStretches:
    def test_they_are_spread_over_the_film_and_inside_it(self):
        pieces = SubtitleTiming().stretches(_film(), 600)

        assert len(pieces) == 4
        assert pieces[0].start < 150 < 400 < pieces[-1].start
        assert all(piece.end <= 600 for piece in pieces)

    def test_no_lines_no_stretches(self):
        assert SubtitleTiming().stretches([], 600) == []
