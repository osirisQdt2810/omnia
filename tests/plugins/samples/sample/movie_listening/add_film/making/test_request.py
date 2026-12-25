from __future__ import annotations

from omnia.plugins.samples.sample.movie_listening.add_film.making.request import (
    slug_of,
)


class TestSlug:
    def test_plain_words_with_dashes(self):
        assert slug_of("Tears of Steel (2012)") == "tears-of-steel-2012"
        assert slug_of("Đất rừng phương Nam") == "dat-rung-phuong-nam"

    def test_a_name_with_no_latin_letters_gets_a_steady_code(self):
        assert slug_of("千と千尋") == slug_of("千と千尋") != slug_of("君の名は")
        assert slug_of("千と千尋").startswith("film-")
