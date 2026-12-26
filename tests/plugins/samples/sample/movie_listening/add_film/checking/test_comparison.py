from __future__ import annotations

import pytest

from omnia.plugins.samples.sample.movie_listening.add_film.checking import (
    HeardComparison,
)
from omnia.plugins.samples.sample.movie_listening.add_film.hearing import SpokenWord
from tests.plugins.samples.sample.movie_listening.add_film.fakes import line

LINES = (
    line(1, 3, "When is lunch served?"),
    line(4, 6, "The boat leaves at noon, every Sunday."),
)


def _heard(late: float = 0.0) -> list[SpokenWord]:
    words = [
        (one.start + (one.end - one.start) * n / len(one.words), word)
        for one in LINES
        for n, word in enumerate(one.words)
    ]
    return [SpokenWord(w.lower(), at + late, at + late + 0.2) for at, w in words]


def _compare(heard, *, lines=LINES, timed=True):
    return HeardComparison().compare(lines, heard, timed=timed)


class TestCompare:
    def test_a_subtitle_that_is_said_passes_and_gets_its_word_times(self):
        result = _compare(_heard(0.2))

        assert result.findings == () and result.heard == {0, 1}
        assert all(one.timed for one in result.lines)
        assert result.lines[0].starts[0] == pytest.approx(1.2)

    def test_another_film_fails(self):
        other = [
            SpokenWord(w, n, n + 1)
            for n, w in enumerate(["a", "b", "c", "d", "e", "f", "g"])
        ]

        result = _compare(other)

        assert result.findings[0].fails and not any(o.timed for o in result.lines)

    def test_a_late_voice_says_how_early_the_subtitle_is(self):
        (finding,) = _compare(_heard(1.4)).findings

        assert finding.fails and "1.4 s early" in finding.what
        assert "sớm" in finding.what.vi

    def test_a_line_nobody_said_is_flagged(self):
        said_more = (*LINES, line(7, 8, "Nothing like this at all"))

        findings = _compare(_heard(), lines=said_more).findings

        assert {finding.line for finding in findings} == {2}

    def test_a_word_not_heard_is_timed_between_its_neighbours(self):
        heard = _heard()
        del heard[1]

        starts = _compare(heard).lines[0].starts

        assert starts[0] < starts[1] < starts[2]

    def test_without_times_the_words_are_compared_and_nothing_is_timed(self):
        flat = [SpokenWord(word.text, 0, 0) for word in _heard()]

        result = _compare(flat, timed=False)

        assert result.findings == () and result.lines == LINES
