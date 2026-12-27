from __future__ import annotations

from omnia.core.intelligence.speech.recordings import SpeechMap
from omnia.plugins.samples.sample.movie_listening.add_film.hearing import PieceCutter
from tests.plugins.samples.sample.movie_listening.add_film.fakes import levels


def _cut(length, spoken, cutter=None):
    return (cutter or PieceCutter()).cut(SpeechMap(levels(length, spoken)))


class TestCut:
    def test_long_silence_is_in_no_piece(self):
        pieces = _cut(60, [(5, 8), (40, 43)])

        assert [(round(p.start), round(p.end)) for p in pieces] == [(5, 8), (40, 43)]

    def test_no_piece_is_longer_than_it_may_be(self):
        talk = [(n * 5, n * 5 + 4.4) for n in range(40)]

        pieces = _cut(200, talk)

        assert max(p.end - p.start for p in pieces) <= 60.6
        # Nothing said is lost between two pieces.
        for start, end in talk:
            assert any(p.start <= start and end - 0.1 <= p.end for p in pieces)

    def test_talk_with_no_pause_is_still_cut(self):
        pieces = PieceCutter(longest=10, enough=5).cut(
            SpeechMap(levels(60, [(20, 55)]))
        )

        assert len(pieces) >= 3
        assert all(p.end - p.start <= 10.5 for p in pieces)

    def test_a_silent_sound_has_no_pieces(self):
        assert _cut(30, []) == []

    def test_by_line_gives_one_piece_a_phrase(self):
        pieces = _cut(20, [(3, 5), (6, 8), (9, 11)], PieceCutter.by_line())

        assert len(pieces) == 3
