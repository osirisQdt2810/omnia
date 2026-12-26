"""The words for a film and for a podcast: never one's in the other's window."""

from __future__ import annotations

import dataclasses
import string
from pathlib import Path

from tests.gui import aqt_stubs  # noqa: F401  (installs the stubs)

from omnia.core.system.native_runtimes.audio_codec.film import FilmInfo  # isort: skip
from omnia.gui.samples.sample.movie_listening.add_film.choices import (  # isort: skip
    PODCASTS,
    VIDEOS,
)
from omnia.gui.samples.sample.movie_listening.add_film.wording import (  # isort: skip
    EPISODE,
    FILM,
    Wording,
)


class TestWhichWords:
    def test_a_file_with_no_picture_is_an_episode(self):
        assert Wording.of(None) is FILM
        assert Wording.of(FilmInfo(Path("a.mkv"), 60, video=0)) is FILM
        # A cover is not a picture: the codec leaves it out.
        assert Wording.of(FilmInfo(Path("a.mp3"), 60)) is EPISODE

    def test_an_episode_has_no_scenes(self):
        for text in dataclasses.astuple(EPISODE):
            assert not {"film", "scene", "scenes"} & set(text.lower().split())
            assert "cảnh" not in text.vi and "phim" not in text.vi

    def test_both_say_the_same_things(self):
        def holes(text: str) -> list:
            return [name for _, name, _, _ in string.Formatter().parse(text) if name]

        for film, episode in zip(
            dataclasses.astuple(FILM), dataclasses.astuple(EPISODE), strict=True
        ):
            assert holes(film) == holes(episode) == holes(episode.vi)

    def test_the_usual_sound_files_are_offered(self):
        assert {".mp3", ".m4a", ".wav"} <= set(PODCASTS)
        assert not set(PODCASTS) & set(VIDEOS)
