"""The IPA field, there and back (pure)."""

from __future__ import annotations

from omnia.plugins.samples.sample.movie_listening.scene.fields import (
    FilmLine,
    IpaRows,
)


class TestTheField:
    def test_a_row_a_line_under_its_own_start(self):
        said = [
            (FilmLine(2, 4, "Hello Zorblax"), ("həˈloʊ", "")),
            (FilmLine(5.5, 6, "Go!"), ("ɡoʊ",)),
        ]

        field = IpaRows.write(said)

        assert field == "0:02.0 = həˈloʊ -<br>0:05.5 = ɡoʊ"
        assert IpaRows.read(field) == {
            "0:02.0": ("həˈloʊ", ""),
            "0:05.5": ("ɡoʊ",),
        }

    def test_a_line_nobody_can_say_gets_no_row(self):
        assert IpaRows.write([(FilmLine(2, 4, "Zorblax"), ("",))]) == ""

    def test_a_broken_row_is_left_out(self):
        assert IpaRows.read("no equals<br>0:01.0 = aɪ") == {"0:01.0": ("aɪ",)}
