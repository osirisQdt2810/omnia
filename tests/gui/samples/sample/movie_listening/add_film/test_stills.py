"""What there is to see of a film: stills, a wave, and what is let go of."""

from __future__ import annotations

import pytest

from tests.gui.samples.sample.movie_listening.add_film.stand_ins import (
    Service,
    episode,
    film,
)

from omnia.gui.samples.sample.movie_listening.add_film.stills import (  # isort: skip
    FilmPictures,
)


@pytest.fixture
def shown():
    service, told = Service(), []
    pictures = FilmPictures(service, lambda topic, what: told.append((topic, what)))
    return pictures, service.started, told


class TestAFilm:
    def test_its_stills_one_by_one_then_a_large_one(self, shown):
        pictures, started, told = shown
        pictures.of_film(film())
        started["stills"].still(3, b"jpg")
        started["stills"].large(b"large")

        assert started["stills"].count == 8
        assert told[0] == ("film", None)
        assert told[1] == ("still", {"number": 3, "src": "data:image/jpeg;base64,anBn"})
        assert told[2][0] == "large"

    def test_a_podcast_has_a_wave(self, shown):
        pictures, started, told = shown
        pictures.of_film(episode())
        started["waves"].done([(1, 2, 3)])

        assert told[-1] == ("wave", (1, 2, 3)) and "stills" not in started

    def test_another_film_ends_the_one_before(self, shown):
        pictures, started, _ = shown
        pictures.of_film(film())
        before = started["stills"].stop
        pictures.of_film(film())

        assert before.is_set() and not started["stills"].stop.is_set()
        pictures.stop()
        assert started["stills"].stop.is_set()


class TestTheScenes:
    def test_the_stills_there_are_and_waves_for_sounds(self, shown, tmp_path):
        pictures, started, told = shown
        (tmp_path / "1.jpg").write_bytes(b"jpg")
        pictures.of_scenes(
            [
                (1, tmp_path / "1.webm", tmp_path / "1.jpg"),
                (2, tmp_path / "2.webm", tmp_path / "2.jpg"),
                (3, tmp_path / "3.mp3", tmp_path / "3.jpg"),
            ]
        )
        started["waves"].done([(5, 6)])

        assert list(told[0][1]["stills"]) == [1]
        assert started["waves"].paths == [tmp_path / "3.mp3"]
        assert told[1] == ("scenes", {"waves": {3: (5, 6)}})
