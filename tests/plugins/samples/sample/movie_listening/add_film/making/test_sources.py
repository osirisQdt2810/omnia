from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import pytest

from omnia.core.intelligence.providers.errors import ProviderError
from omnia.core.system.native_runtimes.audio_codec.film import FilmInfo, FilmTrack
from omnia.plugins.samples.sample.movie_listening.add_film.making.request import (
    FILE,
    MODEL,
    TRACK,
    LineSource,
)
from omnia.plugins.samples.sample.movie_listening.add_film.making.sources import (
    SourceFinder,
    SourceReader,
)

EN = "1\n00:00:01,000 --> 00:00:02,000\nAnd you know the way to the shop.\n"
VI = "1\n00:00:01,000 --> 00:00:02,000\nCậu biết đường tới cửa hàng mà, phải không? Ừ, tất cả đều ở đấy.\n"


class TestTitle:
    @pytest.mark.parametrize(
        ("name", "title"),
        [
            ("Tears.of.Steel.2012.720p.BluRay.x264.mp4", "Tears of Steel"),
            ("Tears of Steel (2012) [site].mkv", "Tears of Steel"),
            ("Some_Film_1080p.mkv", "Some Film"),
            ("2012.mp4", "2012"),
        ],
    )
    def test_the_release_words_are_not_the_name(self, name, title):
        assert SourceFinder.title(Path(name)) == title


class TestFind:
    def test_files_beside_the_film_and_tracks_inside_it(self, tmp_path):
        film = tmp_path / "Tears of Steel (2012).mkv"
        (tmp_path / "Tears.of.Steel.2012.720p.srt").write_text(EN * 5)
        (tmp_path / "tears of steel.vi.srt").write_text("x")
        (tmp_path / "Another film.srt").write_text(EN)
        (tmp_path / "Tears of Steel.txt").write_text(EN)
        tracks = (
            FilmTrack(1, "audio", "aac", "eng"),
            FilmTrack(2, "subtitle", "subrip", "vie", "", True),
            FilmTrack(3, "subtitle", "hdmv_pgs_subtitle", "eng", "", False),
            FilmTrack(4, "subtitle", "subrip", "fre", "Forced", True),
        )

        found = SourceFinder().find(FilmInfo(film, 100, tracks=tracks))

        assert [(one.language, one.name) for one in found] == [
            ("vi", "tears of steel.vi.srt"),
            ("en", "Tears.of.Steel.2012.720p.srt"),
            ("vi", "vie"),
            ("", "fre Forced"),
        ]

    def test_a_folder_that_is_gone_has_nothing(self):
        assert SourceFinder().find(FilmInfo(Path("/nowhere/film.mp4"), 1)) == []


class TestLanguage:
    def test_the_letters_tell_when_the_name_does_not(self, tmp_path):
        path = tmp_path / "film.srt"
        path.write_text(VI * 4, encoding="utf-8")

        assert SourceFinder.language_of(path) == "vi"

    def test_another_language_is_not_guessed(self, tmp_path):
        path = tmp_path / "film.srt"
        path.write_text(EN.replace("And you know the way to the shop", "Qué va") * 9)

        assert SourceFinder.language_of(path) == ""


class TestTheLinesOfOne:
    def test_a_file_a_track_and_a_model(self, tmp_path):
        words = tmp_path / "x.srt"
        words.write_text("1\n00:00:01,000 --> 00:00:02,000\n<i>Hello there.</i>\n")
        tool = SimpleNamespace(
            subtitle=lambda _film, track: [(3, 4, f"Track {track}.")]
        )
        reader, film = SourceReader(tool), Path("x.mkv")

        read = [
            reader.read(film, LineSource(FILE, path=words)),
            reader.read(film, LineSource(TRACK, track=2)),
            reader.read(film, LineSource(MODEL)),
        ]

        assert [[line.text for line in lines] for lines in read] == [
            ["Hello there."],
            ["Track 2."],
            [],
        ]

    def test_a_file_that_is_gone(self, tmp_path):
        with pytest.raises(ProviderError):
            SourceReader(None).read(
                Path("x.mkv"), LineSource(FILE, path=tmp_path / "gone.srt")
            )
