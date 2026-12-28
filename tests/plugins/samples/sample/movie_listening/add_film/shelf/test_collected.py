from __future__ import annotations

from types import SimpleNamespace

import pytest

from omnia.core.system import anki_compat
from omnia.plugins.samples.sample.movie_listening.add_film.shelf import FilmShelf


class _Note(dict):
    def __init__(self, note_id, film, clip, *, reps=0, deck=7, odid=0, cards=1):
        super().__init__(
            Film=film,
            Clip=clip,
            Lines="0:01.0 - 0:30.0 | One.<br>0:31.0 - 1:00.0 | Two.",
        )
        self.id = note_id
        self._cards = [
            SimpleNamespace(reps=reps, did=deck, odid=odid) for _ in range(cards)
        ]

    def cards(self):
        return self._cards


def _video(name):
    return f'<video src="{name}" preload="metadata"></video>'


@pytest.fixture
def shelf(monkeypatch):
    """The shelf over some notes; every search finds all of them."""

    def read(*notes):
        there = {note.id: note for note in notes}
        monkeypatch.setattr(anki_compat, "find_note_ids", lambda _q, _c: list(there))
        monkeypatch.setattr(anki_compat, "get_note_or_none", lambda i, _c: there[i])
        monkeypatch.setattr(anki_compat, "deck_name", lambda i, _c: f"Films::{i}")
        return FilmShelf(["Movie Listening"]).read(object())

    return read


class TestFilmShelf:
    def test_a_films_scenes_are_one_film(self, shelf):
        (film,) = shelf(
            _Note(1, "Tom &amp; Jo", _video("a.webm"), reps=3),
            _Note(2, "Tom &amp; Jo", _video("b &amp; c.webm")),
            _Note(3, "Tom &amp; Jo", _video("d.webm"), deck=9),
        )

        assert (film.name, film.deck) == ("Tom & Jo", "Films::7")
        assert (film.scenes, film.seconds, film.studied) == (3, 180.0, 1)
        # A third of the way in, under the name the file has.
        assert (film.cover, film.talk) == ("b & c.webm", False)

    def test_the_one_added_last_stands_first(self, shelf):
        films = shelf(
            _Note(5, "Old", _video("a.webm")),
            _Note(9, "New", _video("b.webm")),
            _Note(6, "Old", _video("c.webm")),
        )

        assert [film.name for film in films] == ["New", "Old"]

    def test_a_podcast_has_a_sound_for_a_picture(self, shelf):
        (film,) = shelf(_Note(1, "Talk", '<audio src="t.mp3" data-kind="podcast">'))

        assert film.talk and film.cover == "t.mp3"

    def test_a_card_in_a_filtered_deck_counts_for_its_own(self, shelf):
        (film,) = shelf(_Note(1, "A", _video("a.webm"), deck=99, odid=4))

        assert film.deck == "Films::4"

    def test_what_has_no_name_or_no_card_is_left_out(self, shelf):
        assert shelf(_Note(1, "", ""), _Note(2, "A", "", cards=0)) == []

    def test_a_film_whose_clip_is_gone_still_stands_there(self, shelf):
        (film,) = shelf(_Note(1, "A", ""))

        assert (film.cover, film.talk) == ("", False)
