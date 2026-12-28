"""My films: the shelf, its pictures, and where a press leads."""

from __future__ import annotations

import threading

import pytest

from tests.gui.samples.sample.movie_listening.add_film.stand_ins import draft, made
from tests.gui.shell.kit.maker.shown import ask, headless

from omnia.core.system import anki_compat  # isort: skip
from omnia.gui.samples.sample.movie_listening.add_film.shelf import (  # isort: skip
    ShelfWindow,
)
from omnia.plugins.samples.sample.movie_listening.add_film.shelf import (  # isort: skip
    ShelvedFilm,
)

_FILMS = [
    ShelvedFilm("A Film", "Films::A", 24, 1500.0, 6, "a.webm", talk=False),
    ShelvedFilm("Talk", "Podcasts", 1, 15.0, 0, "t.mp3", talk=True),
]


class _Service:
    def __init__(self):
        self.drafts, self.did, self.stop = [], [], threading.Event()

    def waiting(self):
        return self.drafts

    def read(self, on_done, on_failed):
        self.found, self.failed = on_done, on_failed

    def covers(self, _films, on_cover):
        self.cover = on_cover
        return self.stop

    def add(self):
        self.did.append("add")

    def go_on(self, name):
        self.did.append(("go_on", name))

    def drop(self, name):
        self.did.append(("drop", name))
        self.drafts = []


@pytest.fixture
def seen(monkeypatch):
    return headless(monkeypatch)


@pytest.fixture
def service():
    return _Service()


@pytest.fixture
def shelf(seen, service, tmp_path):
    service.drafts = [draft(tmp_path, made(1, tmp_path), made(2, tmp_path))]
    window = ShelfWindow(service, None)
    window.look()
    service.found(_FILMS)
    return window


class TestTheShelf:
    def test_it_says_that_it_looks(self, seen, service):
        ShelfWindow(service, None).look()

        assert seen.state()["step"] == "look"

    def test_each_film_and_those_not_added(self, shelf, seen):
        state = seen.state()

        assert [
            (f["name"], f["size"], f["studied"], f["share"]) for f in state["films"]
        ] == [
            ("A Film", "24 scenes · 25 min", "6 of 24 studied", 0.25),
            ("Talk", "1 part · 15 s", "0 of 1 studied", 0),
        ]
        assert state["waiting"] == [
            {"name": "A Film", "said": "2 scenes, not added yet"}
        ]

    def test_the_pictures_come_beside_it(self, shelf, seen, service):
        service.cover("A Film", b"jpeg")
        service.cover("Talk", (3, 9))
        still, wave = seen.topic("cover")

        assert still["src"].startswith("data:image/jpeg;base64,")
        assert wave == {"name": "Talk", "wave": [3, 9]}

    def test_when_they_cannot_be_read_it_says_so(self, seen, service):
        ShelfWindow(service, None).look()
        service.failed(OSError("locked"))

        assert seen.state()["say"] == "locked"


class TestWhereAPressLeads:
    def test_a_film_opens_its_deck(self, shelf, seen, service, monkeypatch):
        shown = []
        monkeypatch.setattr(
            anki_compat, "show_deck", lambda name, **how: shown.append((name, how))
        )
        ask(shelf, "open", name="Gone")
        assert shown == [] and seen.ended == []

        ask(shelf, "open", name="A Film")
        assert shown == [("Films::A", {"leave_review": True})]
        assert seen.ended == [1] and service.stop.is_set()

    def test_one_not_added_goes_on_or_is_thrown_away(self, shelf, seen, service):
        ask(shelf, "drop", name="A Film")
        assert seen.state()["waiting"] == [] and seen.ended == []

        ask(shelf, "go_on", name="A Film")
        assert service.did == [("drop", "A Film"), ("go_on", "A Film")]
        assert seen.ended == [1]

    def test_add_a_film(self, shelf, seen, service):
        ask(shelf, "add")

        assert service.did == ["add"] and seen.ended == [1]
