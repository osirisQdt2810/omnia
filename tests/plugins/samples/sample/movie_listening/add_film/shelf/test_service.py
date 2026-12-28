from __future__ import annotations

from types import SimpleNamespace

import pytest

from omnia.core.intelligence.providers.errors import ProviderError
from omnia.core.system import anki_compat
from omnia.plugins.samples.sample.movie_listening.add_film.making.service import (
    AddFilmService,
)
from omnia.plugins.samples.sample.movie_listening.add_film.shelf import (
    ShelfService,
    ShelvedFilm,
)


class _Tool:
    """A film tool that says what it was asked for."""

    def __init__(self):
        self.asked = []

    def probe(self, clip):
        self.asked.append(clip.name)
        if clip.name == "bad.webm":
            raise ProviderError("no picture")
        return clip

    def stills(self, _film, _count):
        return b"jpeg"

    def waves(self, clips, _bars):
        self.asked += [clip.name for clip in clips]
        return [(1, 2)]


def _film(name, cover, *, talk=False):
    return ShelvedFilm(name, "Films::" + name, 2, 60.0, 0, cover, talk)


@pytest.fixture
def tool():
    return _Tool()


@pytest.fixture
def service(monkeypatch, tmp_path, tool):
    """The shelf over a media folder with three clips; background work runs at once."""
    for name in ("a.webm", "bad.webm", "t.mp3"):
        (tmp_path / name).write_bytes(b"x")

    def at_once(op, *, on_success, on_failure, uses_collection=True):
        on_success(op())

    monkeypatch.setattr(anki_compat, "media_dir", lambda: str(tmp_path))
    monkeypatch.setattr(anki_compat, "run_in_background", at_once)
    monkeypatch.setattr(anki_compat, "run_on_main", lambda run: run())
    monkeypatch.setattr(ShelfService, "_covers", {})
    maker = SimpleNamespace(waiting=[], open=lambda *_: None)
    return ShelfService(["Movie Listening"], maker, tool=lambda _stop: tool)


class TestThePictures:
    def test_a_still_a_wave_and_none(self, service):
        told = []
        service.covers(
            [
                _film("A", "a.webm"),
                _film("Bad", "bad.webm"),
                _film("Talk", "t.mp3", talk=True),
                _film("Gone", "gone.webm"),
                _film("None", ""),
            ],
            lambda name, cover: told.append((name, cover)),
        )

        assert told == [("A", b"jpeg"), ("Talk", (1, 2))]

    def test_a_picture_is_made_once(self, service, tool):
        for _ in range(2):
            service.covers([_film("A", "a.webm")], lambda *_: None)

        assert tool.asked == ["a.webm"]


class TestLifecycle:
    def test_on_it_is_in_the_menu_and_off_it_is_gone(self, service, monkeypatch):
        shown = []
        monkeypatch.setattr(
            anki_compat,
            "add_tools_menu_action",
            lambda label, _run: shown.append(str(label)) or str(label),
        )
        monkeypatch.setattr(anki_compat, "remove_tools_menu_action", shown.remove)
        service.start()
        assert shown == ["Omnia · My films"] and ShelfService.running() is service

        service.stop()
        assert shown == [] and ShelfService.running() is None

    def test_add_a_film_opens_what_waits(self, service, monkeypatch):
        opened = []
        maker = SimpleNamespace(open=lambda *film: opened.append(film))
        monkeypatch.setattr(AddFilmService, "running", staticmethod(lambda: maker))
        service.add()
        service.go_on("A Film")

        assert opened == [(), ("A Film",)]
