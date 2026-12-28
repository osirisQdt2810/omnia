"""What the window asks: the models there are, the work started, and what is saved."""

from __future__ import annotations

import pytest

from omnia.core.intelligence.providers.errors import ProviderError
from omnia.core.system import anki_compat
from omnia.plugins.samples.sample.movie_listening.quiz.completing import (
    CompletingService,
    OlderScenes,
)
from tests.plugins.samples.sample.movie_listening.quiz.completing.test_job import (
    _Writer,
    scene,
)


@pytest.fixture
def saved(monkeypatch):
    """What is written, with the work run at once."""
    found: list = []

    def background(op, *, on_success, on_failure, uses_collection):
        assert uses_collection is False
        try:
            on_success(op())
        except ProviderError as exc:
            on_failure(exc)

    monkeypatch.setattr(anki_compat, "run_in_background", background)
    monkeypatch.setattr(anki_compat, "run_on_main", lambda run: run())
    monkeypatch.setattr(
        anki_compat,
        "run_collection_op",
        lambda op, on_success, on_failure: on_success(op("col")),
    )
    monkeypatch.setattr(
        OlderScenes, "write", lambda _s, col, values: found.append((col, values))
    )
    return found


def _start(service, **ticked):
    told: list = []
    service.start(
        [scene(1)],
        **ticked,
        on_progress=lambda *_step: None,
        on_done=told.append,
        on_failed=told.append,
    )
    return told


def test_what_was_written_is_saved_then_told(saved):
    [done] = _start(CompletingService(["Film"], _Writer([])), ipa=True, questions=True)

    [(col, values)] = saved
    assert col == "col" and set(values[1]) == {"IPA", "Talk"} and done.values == values


def test_nothing_written_saves_nothing(saved):
    [done] = _start(
        CompletingService(["Film"], _Writer([])), ipa=False, questions=False
    )

    assert saved == [] and done.values == {}


def test_why_there_is_no_model():
    def none(_note_type, _film):
        raise ProviderError("Add a key first.")

    assert CompletingService(["Film"], none).no_model([scene(1)]) == "Add a key first."
    assert CompletingService(["Film"], _Writer([])).no_model([scene(1)]) == ""


@pytest.mark.parametrize("lacking", [[scene(1)], []])
def test_the_scenes_are_read_off_the_qt_thread(monkeypatch, lacking):
    def none(_note_type, _film):
        raise ProviderError("Add a key first.")

    # It reads the collection: Anki's own thread for that.
    monkeypatch.setattr(
        anki_compat,
        "run_in_background",
        lambda op, *, on_success, on_failure: on_success(op()),
    )
    monkeypatch.setattr(OlderScenes, "lacking", lambda _self: lacking)
    told: list = []
    CompletingService(["Film"], none).look(lambda *what: told.append(what), told.append)

    assert told == [(lacking, "Add a key first." if lacking else "")]
