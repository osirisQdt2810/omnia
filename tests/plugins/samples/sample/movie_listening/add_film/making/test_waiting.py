from __future__ import annotations

from tests.gui.samples.sample.movie_listening.add_film.stand_ins import draft

from omnia.plugins.samples.sample.movie_listening.add_film.making.waiting import (  # isort: skip
    WaitingFilms,
)


def _draft(tmp_path, folder):
    (tmp_path / folder).mkdir()
    return draft(tmp_path / folder)


class TestWaitingFilms:
    def test_one_waits_until_it_is_taken(self, tmp_path):
        films, made = WaitingFilms(), _draft(tmp_path, "a")
        films.put(made)

        assert list(films) == [made]
        assert films.take("A Film") is made and films.take("A Film") is None
        assert (tmp_path / "a").exists()  # whoever took it has its clips

    def test_the_newer_of_a_film_takes_the_place_of_the_older(self, tmp_path):
        films, newer = WaitingFilms(), _draft(tmp_path, "b")
        films.put(_draft(tmp_path, "a"))
        films.put(newer)

        assert list(films) == [newer] and not (tmp_path / "a").exists()

    def test_thrown_away_its_clips_go_too(self, tmp_path):
        films = WaitingFilms()
        films.put(_draft(tmp_path, "a"))
        films.drop("Another")
        films.clear()

        assert list(films) == [] and not (tmp_path / "a").exists()
