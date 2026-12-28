"""The Complete older scenes window: look, ask, work, tell; Stop and closing."""

from __future__ import annotations

import threading
from types import SimpleNamespace

import pytest

from tests.gui.shell.kit.maker.shown import ask, headless

from omnia.gui.samples.sample.movie_listening.quiz import (  # isort: skip
    CompletingWindow,
)
from omnia.plugins.samples.sample.movie_listening.quiz.completing import (  # isort: skip
    Completed,
)
from omnia.plugins.samples.sample.movie_listening.quiz.completing.job import (  # isort: skip
    ASKING,
    SAYING,
)
from tests.plugins.samples.sample.movie_listening.quiz.completing.test_job import (  # isort: skip
    scene,
)


class _Service:
    def look(self, on_found, on_failed):
        self.found, self.no = on_found, on_failed

    def start(self, scenes, *, ipa, questions, on_progress, on_done, on_failed):
        self.run = SimpleNamespace(
            wanted=(ipa, questions),
            step=on_progress,
            done=on_done,
            failed=on_failed,
            stop=threading.Event(),
        )
        return self.run.stop


@pytest.fixture
def seen(monkeypatch):
    return headless(monkeypatch)


@pytest.fixture
def service():
    return _Service()


@pytest.fixture
def window(seen, service):
    window = CompletingWindow(service, None)
    assert seen.state()["step"] == "look"
    service.found([scene(1), scene(2)], "")
    return window


class TestTheWork:
    def test_what_is_ticked_is_what_is_written(self, window, seen, service):
        ask(window, "tick", name="ipa", on=False)
        ask(window, "start")

        assert service.run.wanted == (False, True)
        assert [s["name"] for s in seen.state()["work"]["steps"]] == ["Questions"]

    def test_where_it_is_and_how_it_went(self, window, seen, service):
        ask(window, "start")
        service.run.step(SAYING, 1, 2)
        assert seen.state()["work"]["said"] == "Looking up how each word is said"
        service.run.step(ASKING, 0, 2)
        assert seen.state()["work"]["said"] == "Writing the questions of scene 1 of 2"

        service.run.done(Completed({1: {}}))
        assert seen.state() == {"step": "done", "said": ["Scenes completed: 1."]}

    def test_stop_waits_for_the_request_and_tells_what_is_ready(
        self, window, seen, service
    ):
        ask(window, "start")
        ask(window, "stop")
        service.run.step(ASKING, 1, 2)

        assert service.run.stop.is_set()
        assert seen.state()["stopping"].startswith("Stopping after this request")

        service.run.done(Completed({1: {}}))
        assert seen.state()["step"] == "done"

    def test_what_cannot_be_saved_is_said(self, window, seen, service):
        ask(window, "start")
        service.run.failed(OSError("locked"))

        assert seen.state()["said"] == ["They could not be saved: locked"]

    def test_closed_while_it_works_it_asks_then_stops(self, window, seen, service):
        ask(window, "start")
        seen.answer = False
        ask(window, "close")
        assert not service.run.stop.is_set() and seen.ended == []

        seen.answer = True
        ask(window, "close")
        told = len(seen.told)
        service.run.done(Completed({1: {}}))

        assert service.run.stop.is_set() and seen.ended == [0]
        assert len(seen.questions) == 2 and len(seen.told) == told

    def test_nothing_starts_before_the_scenes_are_read(self, seen, service):
        window = CompletingWindow(service, None)
        ask(window, "start")

        assert not hasattr(service, "run")
