from __future__ import annotations

import pytest

from omnia.plugins.samples.sample.movie_listening.add_film.lines import (
    NoteLines,
    clock,
)
from tests.plugins.samples.sample.movie_listening.add_film.fakes import line


class TestClock:
    @pytest.mark.parametrize(
        ("seconds", "shown"),
        [(0, "0:00.0"), (59.96, "1:00.0"), (83.45, "1:23.4"), (3661, "1:01:01.0")],
    )
    def test_tenths(self, seconds, shown):
        assert clock(seconds) == shown

    def test_whole_seconds(self):
        assert clock(83.9, tenths=False) == "1:23"


class TestFields:
    def _note(self):
        return NoteLines.of_scene(
            [
                line(
                    100.5, 102, "Tom & I", vi="Tom và tôi", starts=(100.5, 101, 101.2)
                ),
                line(103, 104, "a | b"),
            ],
            100,
            {1: "look <here>"},
        )

    def test_lines_are_in_the_clips_time_one_row_each(self):
        assert self._note().lines_field == (
            "0:00.5 - 0:02.0 | Tom &amp; I | Tom và tôi<br>0:03.0 - 0:04.0 | a   b"
        )

    def test_words_are_kept_under_the_lines_own_start(self):
        assert self._note().words_field == "0:00.5 = 0 50 70"

    def test_checks_name_the_row_and_are_text(self):
        assert self._note().check_field == "2: look &lt;here&gt;"


class TestRead:
    def test_a_written_field_reads_back(self):
        written = NoteLines.of_scene(
            [line(1, 2, "Tom & I", vi="Tom và tôi"), line(3, 4, "Go")], 0, {}
        )

        read = NoteLines.read(written.lines_field)

        assert [(r.start, r.end, r.text, r.vi) for r in read] == [
            (1, 2, "Tom & I", "Tom và tôi"),
            (3, 4, "Go", ""),
        ]

    def test_the_editors_own_rows_read_and_a_broken_one_is_left_out(self):
        field = "0:01 - 0:02 | a<div>broken</div><div>0:03.5 – 0:04 | b&nbsp;c |</div>"

        assert [r.text for r in NoteLines.read(field)] == ["a", "b c"]
