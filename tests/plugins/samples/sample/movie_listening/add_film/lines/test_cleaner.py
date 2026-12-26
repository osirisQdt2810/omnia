from __future__ import annotations

import pytest

from omnia.plugins.samples.sample.movie_listening.add_film.lines import LineCleaner
from tests.plugins.samples.sample.movie_listening.add_film.fakes import line


class TestWordsOf:
    @pytest.mark.parametrize(
        ("written", "said"),
        [
            ("<i>Stay here.</i>", "Stay here."),
            ("{\\an8}Up there.", "Up there."),
            ("JOHN: Come in.", "Come in."),
            ("Mrs. Smith: Sit down.", "Sit down."),
            ("- Ready?\n- Always.", "Ready? Always."),
            ("[door slams] Who is it?", "Who is it?"),
            ("(sighs)", ""),
            ("♪ la la la ♪", ""),
            ("MUSIC", ""),
            ("Subtitles by somebody", ""),
            ("www.example.com", ""),
            ("...", ""),
            ("One | two", "One two"),
            # Direction marks some subtitles carry on every line.
            ("\u200e- Ready\u200e?\n\u200e- Always\u200e.", "Ready? Always."),
            # Speech that only looks like a label.
            ("Remember: never look back.", "Remember: never look back."),
            ("I love music.", "I love music."),
        ],
    )
    def test_only_what_is_said_stays(self, written, said):
        assert LineCleaner().words_of(written) == said


class TestClean:
    def test_empty_lines_go(self):
        kept = LineCleaner().clean([line(0, 1, "[wind]"), line(1, 2, "Go.")])

        assert [one.text for one in kept] == ["Go."]

    def test_word_times_go_with_words_taken_out(self):
        timed = line(0, 1, "BOB: Go now", starts=(0.0, 0.2, 0.4))
        plain = line(1, 2, "Go now", starts=(1.0, 1.4))

        cleaned = LineCleaner().clean([timed, plain])

        assert cleaned[0].starts == ()
        assert cleaned[1].starts == (1.0, 1.4)
