"""The window from the film to the scenes added: each step, Stop, Back, and closing."""

from __future__ import annotations

from pathlib import Path

import pytest

from tests.gui.samples.sample.movie_listening.add_film.stand_ins import (
    Service,
    draft,
    film,
    made,
)
from tests.gui.shell.kit.maker.shown import ask, headless

from omnia.core.system import anki_compat  # isort: skip
from omnia.core.system.native_runtimes.audio_codec.film import (  # isort: skip
    FilmCancelledError,
)
from omnia.gui.samples.sample.movie_listening.add_film import (  # isort: skip
    AddFilmWindow,
)
from omnia.plugins.samples.sample.movie_listening.add_film.making.job import (  # isort: skip
    CUTTING,
)


@pytest.fixture
def seen(monkeypatch):
    return headless(monkeypatch)


@pytest.fixture
def service():
    return Service()


@pytest.fixture
def chosen(seen, service, tmp_path):
    """The window with a film chosen."""
    window = AddFilmWindow(service, None)
    window.open_film(tmp_path / "A.Film.2010.mkv")
    service.started["probe"].done(film(tmp_path / "A.Film.2010.mkv"))
    return window


@pytest.fixture
def scenes(chosen, service, tmp_path):
    """The window with two scenes made."""
    ask(chosen, "make")
    folder = tmp_path / "made"
    folder.mkdir()
    service.started["make"].done(draft(folder, made(1, folder), made(2, folder)))
    return chosen


class TestOpening:
    def test_an_empty_screen(self, seen, service):
        AddFilmWindow(service, None)
        said = seen.state()

        assert (said["step"], said["codec"], said["asked"]) == ("open", "", "")

    def test_the_codec_is_offered_then_the_film_asked_for_is_read(self, seen, service):
        service.ready = False
        window = AddFilmWindow(service, None)
        window.open_film(Path("A Film.mkv"))
        assert (seen.state()["codec"], seen.state()["asked"]) == (
            "needed",
            "A Film.mkv",
        )
        assert "probe" not in service.started

        ask(window, "install")
        assert seen.state()["codec"] == "installing"
        service.started["install"].failed(OSError("no network"))
        assert (seen.state()["codec"], seen.state()["say"]) == ("needed", "no network")

        ask(window, "install")
        service.started["install"].done()
        assert service.started["probe"].path == Path("A Film.mkv")
        assert seen.state()["reading"]

    def test_a_file_that_cannot_be_read_says_why(self, seen, service):
        window = AddFilmWindow(service, None)
        window.open_film(Path("x.mkv"))
        service.started["probe"].failed(ValueError("no film"))

        assert (seen.state()["step"], seen.state()["say"]) == ("open", "no film")
        assert not seen.state()["reading"]

    def test_a_film_chosen_meanwhile_is_the_one_shown(self, seen, service):
        window = AddFilmWindow(service, None)
        window.open_film(Path("first.mkv"))
        first = service.started["probe"]
        window.open_film(Path("second.mkv"))
        first.done(film(Path("first.mkv")))
        assert seen.state()["step"] == "open"

        service.started["probe"].done(film(Path("second.mkv")))
        assert seen.state()["name"] == "second"

    def test_a_file_is_picked(self, seen, service, monkeypatch):
        window = AddFilmWindow(service, None)
        monkeypatch.setattr(anki_compat, "pick_file", lambda **_: "")
        ask(window, "pick_film")
        assert "probe" not in service.started

        monkeypatch.setattr(anki_compat, "pick_file", lambda **_: "/films/x.mkv")
        ask(window, "pick_film")
        assert service.started["probe"].path == Path("/films/x.mkv")


class TestChoosing:
    def test_what_the_page_sends_is_what_is_asked_for(self, chosen, service):
        ask(chosen, "name", name="My film")
        ask(chosen, "choose", row="picture", key="clear")
        ask(chosen, "compare", on=False)
        ask(chosen, "part", end="from", typed="1:00")
        ask(chosen, "part", end="to", at=600)
        ask(chosen, "make")
        request = service.started["make"].request

        assert (request.name, request.picture.width) == ("My film", 640)
        assert (request.start, request.end, request.compare) == (60, 600, False)

    def test_the_first_minutes_and_all_of_it(self, chosen, seen):
        ask(chosen, "part", what="try")
        assert not seen.state()["part"]["whole"]

        ask(chosen, "part", what="all")
        assert seen.state()["part"]["whole"]

    def test_a_subtitle_is_picked_dropped_and_read(
        self, chosen, seen, service, tmp_path, monkeypatch
    ):
        monkeypatch.setattr(anki_compat, "pick_file", lambda **_: "")
        ask(chosen, "pick_lines", row="english")
        assert "lines" not in service.started

        words = tmp_path / "words.en.srt"
        words.write_text("")
        seen.drops[0](words)
        assert service.started["lines"].source.path == words
        service.started["lines"].done([])
        rows = {row["name"]: row for row in seen.state()["rows"]}
        assert rows["english"]["options"][0]["hint"] == "words.en.srt · 0 lines"

    def test_another_film_begins_anew(self, chosen, seen, service):
        pictures = service.started["stills"].stop
        ask(chosen, "another")

        assert seen.state()["step"] == "open" and pictures.is_set()

    def test_without_the_sample_it_says_so(self, chosen, seen, service):
        service.note_type = ""
        ask(chosen, "make")

        assert "make" not in service.started
        assert seen.state()["say"].startswith("Install the Movie Listening")

    def test_nothing_is_made_while_something_stands_in_the_way(self, chosen, service):
        ask(chosen, "part", end="from", typed="soon")
        ask(chosen, "make")

        assert "make" not in service.started


class TestWorking:
    def test_where_it_is_and_the_still_at_hand(self, chosen, seen, service):
        ask(chosen, "make")
        assert seen.state()["work"]["said"] == "Starting…"

        service.started["make"].step(CUTTING, 4, 12)
        service.started["make"].still(b"jpg")

        assert seen.state()["work"]["said"] == "Cutting scene 5 of 12"
        assert seen.topic("hand")[0].startswith("data:image/jpeg")

    def test_stop_goes_back_and_what_comes_late_is_dropped(
        self, chosen, seen, service, tmp_path
    ):
        ask(chosen, "make")
        ask(chosen, "stop")
        run = service.started["make"]
        assert run.stop.is_set() and seen.state()["step"] == "choose"

        late = draft(tmp_path / "late")
        run.step(CUTTING, 1, 2)
        run.done(late)
        run.failed(FilmCancelledError())

        assert seen.state()["step"] == "choose" and not late.folder.exists()

    def test_a_failure_is_said_over_the_choices(self, chosen, seen, service):
        ask(chosen, "make")
        service.started["make"].failed(ValueError("no line"))

        assert (seen.state()["step"], seen.state()["say"]) == ("choose", "no line")

    def test_a_file_dropped_now_is_left_alone(self, chosen, seen, service):
        ask(chosen, "make")
        before = service.started["probe"]
        seen.drops[0](Path("other.mkv"))

        assert service.started["probe"] is before


class TestTheScenes:
    def test_a_tick_is_told_and_only_the_ticked_are_added(self, scenes, seen, service):
        ask(scenes, "tick", number=1, on=False)
        assert seen.topic("ticks")[-1]["kept"] == [2]

        ask(scenes, "add")
        assert [s.number for s in service.started["add"].scenes] == [2]
        assert seen.topic("adding")[-1]["on"] is True

    def test_once_added_the_clips_go_and_the_window_closes(
        self, scenes, seen, service, tmp_path, monkeypatch
    ):
        said, shown = [], []
        monkeypatch.setattr(
            anki_compat, "show_tooltip", lambda text, _ms: said.append(text)
        )
        monkeypatch.setattr(anki_compat, "show_deck", shown.append)
        ask(scenes, "add")
        service.started["add"].done(2)

        assert said == ["Scenes added to “Movie Listening::A Film”: 2."]
        assert shown == ["Movie Listening::A Film"]
        assert seen.ended == [1] and seen.questions == []
        assert not (tmp_path / "made").exists()

    def test_when_they_cannot_be_added_it_says_so_and_keeps_them(
        self, scenes, seen, service, tmp_path
    ):
        ask(scenes, "add")
        service.started["add"].failed(OSError("disk full"))

        assert "disk full" in seen.topic("adding")[-1]["say"]
        assert (tmp_path / "made").exists()

    def test_back_drops_them_and_the_choices_are_as_they_were(
        self, scenes, seen, tmp_path
    ):
        ask(scenes, "back")

        assert seen.state()["step"] == "choose" and seen.state()["name"] == "A Film"
        assert not (tmp_path / "made").exists()

    def test_a_clip_is_handed_over_or_said_to_be_gone(self, scenes, seen, monkeypatch):
        def at_once(op, *, on_success, on_failure, uses_collection):
            try:
                on_success(op())
            except OSError as exc:
                on_failure(exc)

        monkeypatch.setattr(anki_compat, "run_in_background", at_once)
        ask(scenes, "clip", number=1)
        assert seen.topic("clip")[-1]["src"].startswith("data:video/webm;base64,")

        scenes._sheet.scene(2).clip.unlink()
        ask(scenes, "clip", number=2)
        ask(scenes, "clip", number=9)
        assert seen.topic("clip")[-1] == {"number": 2, "src": ""}

    def test_the_computers_player_takes_one_the_page_cannot_play(
        self, scenes, monkeypatch
    ):
        opened = []
        monkeypatch.setattr(anki_compat, "open_local_path", opened.append)
        ask(scenes, "play_outside", number=2)

        assert [path.suffix for path in opened] == [".webm"]


class TestClosing:
    def test_scenes_not_added_wait_and_go_on_later(
        self, scenes, seen, service, tmp_path, monkeypatch
    ):
        said = []
        monkeypatch.setattr(
            anki_compat, "show_tooltip", lambda text, _ms: said.append(text)
        )
        ask(scenes, "tick", number=1, on=False)
        scenes.reject()

        assert seen.ended == [0] and seen.questions == []
        assert (tmp_path / "made").exists() and "My films" in said[0]
        assert [d.request.name for d in service.waiting] == ["A Film"]

        window = AddFilmWindow(service, None)
        window.go_on("Gone")
        assert seen.state()["step"] == "open"
        window.go_on("A Film")
        assert seen.state()["step"] == "review" and len(seen.state()["scenes"]) == 2
        assert list(service.waiting) == []

    def test_what_the_window_has_at_hand_is_kept(self, scenes, seen, service, tmp_path):
        other = draft(tmp_path / "other")
        service.waiting.put(other)
        scenes.go_on("A Film")

        assert list(service.waiting) == [other]

    def test_my_films_opens_from_the_empty_screen(self, seen, service):
        ask(AddFilmWindow(service, None), "shelf")

        assert service.shelves == 1

    def test_work_under_way_is_asked_about(self, chosen, seen, service):
        ask(chosen, "make")
        seen.answer = False
        chosen.reject()
        assert not service.started["make"].stop.is_set() and seen.ended == []

        seen.answer = True
        chosen.reject()
        assert service.started["make"].stop.is_set() and seen.ended == [0]
        assert "Nothing has been added yet" in seen.questions[0]

    def test_a_closing_profile_stops_the_work(self, chosen, seen, service):
        ask(chosen, "make")
        chosen.abandon()

        assert service.started["make"].stop.is_set() and seen.ended == [0]

    def test_a_film_read_too_late_opens_nothing(self, seen, service):
        window = AddFilmWindow(service, None)
        window.open_film(Path("x.mkv"))
        window.reject()
        told = len(seen.told)
        service.started["probe"].done(film(Path("x.mkv")))

        assert len(seen.told) == told and "stills" not in service.started
