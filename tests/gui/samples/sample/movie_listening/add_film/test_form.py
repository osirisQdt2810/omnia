"""What is asked for: the request, what stands in its way, what the page is told of it."""

from __future__ import annotations

from pathlib import Path

import pytest

from tests.gui.samples.sample.movie_listening.add_film.stand_ins import (
    SOUND,
    Service,
    episode,
    film,
)

from omnia.core.system.native_runtimes.audio_codec.film import FilmTrack  # isort: skip
from omnia.gui.samples.sample.movie_listening.add_film.form import (  # isort: skip
    FilmForm,
)
from omnia.plugins.samples.sample.movie_listening.add_film.making.request import (  # isort: skip
    FILE,
    MODEL,
    NONE,
)
from omnia.plugins.samples.sample.movie_listening.scene.fields import (  # isort: skip
    FilmLine,
)


def _form(service=None, of=None, name="A Film") -> FilmForm:
    return FilmForm(service or Service(), of or film(), name)


def _row(form: FilmForm, name: str) -> dict:
    return next(row for row in form.payload()["rows"] if row["name"] == name)


def _lines(count: int) -> list[FilmLine]:
    return [
        FilmLine(n * 100.0, n * 100.0 + 5, "Shall we go down there now?")
        for n in range(count)
    ]


class TestTheRequest:
    def test_only_the_film_is_needed(self):
        request = _form(name=" A  Film ").request()

        assert (request.name, request.sound) == ("A Film", 1)
        assert (request.english.kind, request.vietnamese.kind) == (MODEL, MODEL)
        assert request.picture.width == 480 and request.compare and request.named
        assert (request.start, request.end) == (0, None)

    def test_what_was_chosen(self):
        form = _form(Service(picture="clear", name_scenes=False))
        assert form.request().picture.width == 640

        form.choose("picture", "sound")
        form.choose("vietnamese", NONE)
        form.choose("no such row", "x")
        form.compare = False
        form.part.type("to", "5:00")
        request = form.request()

        assert request.picture is None and request.vietnamese.kind == NONE
        assert not request.compare and not request.named and request.end == 300

    def test_an_english_track_is_chosen_among_several(self):
        tracks = (
            FilmTrack(1, "audio", language="fre"),
            FilmTrack(4, "audio", language="en"),
        )
        form = _form(of=film(Path("x.mkv"), *tracks))

        assert form.request().sound == 4
        assert [o["hint"] for o in _row(form, "sound")["options"]] == ["fre", "en"]

    def test_one_sound_track_is_no_choice(self):
        assert [row["name"] for row in _form().payload()["rows"]] == [
            "english",
            "vietnamese",
            "picture",
        ]


class TestWhatStandsInTheWay:
    @pytest.mark.parametrize(
        ("change", "row", "words"),
        [
            (lambda f: f.part.type("from", "soon"), "part", "Write a time like"),
            (lambda f: setattr(f, "name", "  "), "name", "name"),
        ],
    )
    def test_a_wrong_time_and_no_name(self, change, row, words):
        form = _form()
        change(form)

        assert form.problem().row == row and words in form.problem().text
        assert form.payload()["ready"] is False and form.payload()["about"] == ""

    def test_a_film_with_no_sound(self):
        silent = film(Path("x.mkv"), FilmTrack(2, "subtitle", text=True))
        form = _form(of=silent)

        assert form.request() is None and "no sound" in form.problem().text
        assert form.payload()["ready"] is False

    def test_no_speech_model_says_why_and_offers_the_settings(self):
        service = Service()
        service.speech = None
        problem = _form(service).problem()

        assert (problem.row, problem.help) == ("english", "settings")
        assert problem.text.endswith("choose a speech model")

    def test_a_model_set_meanwhile_clears_the_way(self):
        service = Service()
        service.speech = service.text = None
        form = _form(service)
        # With no text model the film starts without Vietnamese: that is no problem.
        assert form.request().vietnamese.kind == NONE

        service.speech, service.text = Service().speech, Service().text
        form.look_again(service)

        assert form.problem() is None and form.payload()["ready"]
        assert _row(form, "english")["options"][-1]["hint"] == "ears-1"

    def test_translating_needs_a_text_model(self):
        service = Service()
        service.text = None
        form = _form(service)
        form.choose("vietnamese", MODEL)

        assert form.problem().row == "vietnamese"


class TestASubtitle:
    @pytest.fixture
    def form(self, tmp_path) -> FilmForm:
        (tmp_path / "A Film.en.srt").write_text(
            "1\n00:00:01,000 --> 00:00:02,000\nHello.\n"
        )
        return _form(of=film(tmp_path / "A Film.mkv"))

    def test_the_one_beside_the_film_is_read_once_then_counted(self, form):
        source = form.unread
        assert source.kind == FILE
        assert _row(form, "english")["options"][0]["hint"] == "A Film.en.srt"

        form.heard(source, _lines(12))

        assert form.unread is None
        row = _row(form, "english")
        assert row["options"][0]["hint"] == "A Film.en.srt · 12 lines"
        assert form.payload()["about"].startswith("About 12 scenes")

    def test_a_part_without_a_line_makes_nothing(self, form):
        form.heard(form.unread, _lines(2))
        form.part.type("from", "15:00")
        said = form.payload()

        assert not said["ready"] and "no line in this part" in said["problem"]["text"]

    def test_the_comparison_is_offered_only_with_a_subtitle(self, form):
        assert _row(form, "english")["tick"]["on"] is True

        form.choose("english", MODEL)
        assert _row(form, "english")["tick"] is None

    def test_without_a_speech_model_it_cannot_be_ticked_and_says_why(self, tmp_path):
        (tmp_path / "A Film.en.srt").write_text("")
        service = Service()
        service.speech = None
        form = _form(service, film(tmp_path / "A Film.mkv"))
        tick = _row(form, "english")["tick"]

        assert (tick["on"], tick["off"]) == (False, True)
        assert tick["why"] == "choose a speech model" and form.problem() is None

    def test_one_dropped_goes_to_the_row_of_its_language(self, tmp_path):
        form = _form()
        for name in ("x.vi.srt", "x.en.srt"):
            (tmp_path / name).write_text("")
            form.take_subtitle(tmp_path / name)

        assert form.request().vietnamese.path.name == "x.vi.srt"
        assert form.request().english.path.name == "x.en.srt"


class TestWhatThePageIsTold:
    def test_the_deck_is_asked_once_for_a_name(self):
        service = Service()
        form = _form(service)
        form.payload()
        form.part.put("from", 30)
        form.payload()

        assert service.asked_deck == ["A Film"]
        assert form.payload()["deck"] == "Movie Listening::A Film"

    def test_scenes_there_already_are_said(self):
        service = Service()
        service.scenes_known = 1
        said = _form(service).payload()

        assert said["known"].startswith("1 scene of this film")
        assert "{deck}" in said["about"] and "{some}" not in said["about"]

    def test_a_podcast_has_no_picture_and_parts(self):
        said = _form(of=episode()).payload()

        assert said["talk"] and [r["name"] for r in said["rows"]] == [
            "english",
            "vietnamese",
        ]
        assert said["make"] == "Make the parts" and "parts in the deck" in said["about"]
        assert said["part"]["said"] == "the whole episode"

    def test_the_sizes_follow_the_part(self):
        form = _form()
        whole = [o["hint"] for o in _row(form, "picture")["options"]]
        form.part.type("to", "5:00")

        assert whole == ["at most 30 MB", "at most 45 MB", "at most 4 MB"]
        assert _row(form, "picture")["options"][0]["hint"] == "at most 8 MB"
        assert form.payload()["part"]["said"] == "5:00 of it"

    def test_what_is_heard_in_the_film(self):
        two = film(Path("x.mkv"), SOUND, FilmTrack(2, "audio"))

        assert _form().payload()["told"] == "20:00 · one sound track, English"
        assert _form(of=two).payload()["told"] == "20:00 · 2 sound tracks"
