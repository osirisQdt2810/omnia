"""The Add tapes window from the deck to the tapes added."""

from __future__ import annotations

import threading
from types import SimpleNamespace

import pytest

from tests.gui.shell.kit.maker.shown import ask, headless

from omnia.core.system import anki_compat  # isort: skip
from omnia.gui.samples.sample.dictation_notebook.add_tapes import (  # isort: skip
    AddTapesWindow,
)
from omnia.plugins.samples.sample.dictation_notebook.add_tapes.making.draft import (  # isort: skip
    DraftLine,
    TapeDraft,
    TapesDraft,
)
from omnia.plugins.samples.sample.dictation_notebook.add_tapes.making.job import (  # isort: skip
    HEARING,
    Models,
)
from tests.plugins.samples.sample.dictation_notebook.add_tapes.fakes import (  # isort: skip
    Ear,
    old_tape,
)
from tests.plugins.samples.sample.movie_listening.add_film.fakes import (  # isort: skip
    write_wav,
)


class _Ear(Ear):
    model = "ears-1"


class _Service:
    note_type, ready = "Dictation Notebook", True

    def __init__(self) -> None:
        self.decks = {"A": ([], 0), "B": ([old_tape(1), old_tape(2)], 1)}

    def is_ready(self):
        return self.ready

    def current(self):
        return self

    def models(self):
        return Models(_Ear(), None)

    def notes(self):
        return SimpleNamespace(deck=lambda name: f"Dictation Notebook::{name}")

    def found(self, deck):
        return self.decks[deck]

    def install_codec(self, on_done, on_failed):
        self.install = SimpleNamespace(done=on_done, failed=on_failed)

    def make(self, tapes, *, on_progress, on_done, on_failed):
        self.run = SimpleNamespace(
            tapes=tapes,
            step=on_progress,
            done=on_done,
            failed=on_failed,
            stop=threading.Event(),
        )
        return self.run.stop

    def add(self, deck, tapes, on_done, on_failed):
        self.adding = SimpleNamespace(
            deck=deck, tapes=tapes, done=on_done, failed=on_failed
        )


@pytest.fixture
def reads(monkeypatch):
    """The decks being read: each answers when the test calls it."""
    waiting: list = []

    def background(op, *, on_success, on_failure, **_):
        waiting.append(lambda: on_success(op()))

    monkeypatch.setattr(anki_compat, "run_in_background", background)
    monkeypatch.setattr(anki_compat, "deck_names", lambda: [(1, "A"), (2, "B")])
    monkeypatch.setattr(anki_compat, "selected_deck_id", lambda: 2)
    return waiting


@pytest.fixture
def seen(monkeypatch, reads):
    return headless(monkeypatch)


@pytest.fixture
def service():
    return _Service()


@pytest.fixture
def window(seen, service, reads):
    window = AddTapesWindow(service, None)
    reads.pop()()
    return window


@pytest.fixture
def made(window, service, tmp_path):
    """The window with one tape made, whose second line differs."""
    ask(window, "make")
    folder = tmp_path / "sounds"
    folder.mkdir()
    write_wav(folder / "1.wav", 8)
    lines = (
        DraftLine("A", "One.", start=1, end=2),
        DraftLine("B", "Too.", start=3, end=5, heard="Two."),
    )
    service.run.done(TapesDraft(folder, [TapeDraft(old_tape(1), lines)]))
    return window


class TestTheDeck:
    def test_it_begins_on_the_deck_being_studied(self, window, seen):
        said = seen.state()

        assert (said["chosen"], said["new"], said["made"]) == ("B", 2, 1)
        assert said["ready"] and "ears-1" in said["who"]

    def test_only_the_deck_chosen_last_is_told(self, window, seen, reads):
        ask(window, "deck", name="A")
        ask(window, "deck", name="B")
        late, last = reads
        late()
        assert seen.state()["looking"]
        last()
        assert seen.state()["new"] == 2

    def test_the_codec_first(self, seen, service, reads):
        service.ready = False
        window = AddTapesWindow(service, None)
        reads.pop()()
        assert seen.state()["codec"] == "needed" and not seen.state()["ready"]
        ask(window, "make")
        assert not hasattr(service, "run")

        ask(window, "install")
        service.install.failed(OSError("no network"))
        assert seen.state()["say"] == "no network"
        ask(window, "install")
        service.install.done()
        assert seen.state()["ready"]


class TestTheWork:
    def test_where_it_is(self, window, seen, service):
        ask(window, "make")
        service.run.step(HEARING, 1, 2)
        said = seen.state()

        assert said["work"]["said"] == "Listening to tape 2 of 2"
        assert (said["at"], said["count"], said["label"]) == (2, 2, "T2 · Q2")
        assert [s["name"] for s in said["work"]["steps"]] == [
            "Lines",
            "Compared with the sound",
        ]

    def test_stop_and_a_draft_that_comes_late(self, window, seen, service, tmp_path):
        ask(window, "make")
        ask(window, "stop")
        (tmp_path / "late").mkdir()
        service.run.done(TapesDraft(tmp_path / "late"))

        assert service.run.stop.is_set() and seen.state()["step"] == "choose"
        assert not (tmp_path / "late").exists()

    def test_a_failure_is_said(self, window, seen, service):
        ask(window, "make")
        service.run.failed(ValueError("no sound"))

        assert (seen.state()["step"], seen.state()["say"]) == ("choose", "no sound")


class TestTheLines:
    def test_a_line_is_played_as_the_card_will(self, made, seen, monkeypatch):
        played = []
        monkeypatch.setattr(
            anki_compat, "play_audio", lambda data, ext: played.append((len(data), ext))
        )
        ask(made, "play", number=0)
        ask(made, "play", number=5)

        assert [ext for _size, ext in played] == ["wav"] and played[0][0] > 60_000
        assert seen.topic("playing") == [{"number": 0, "seconds": 2}]

    def test_the_ticks_decide_whose_words_are_added(
        self, made, seen, service, tmp_path, monkeypatch
    ):
        ask(made, "tick", number=0, on=False)
        assert seen.topic("ticks")[-1] == {"taken": []}
        ask(made, "tick_all", on=True)
        ask(made, "add")
        assert service.adding.deck == "B"
        assert [line.text for line in service.adding.tapes[0].lines] == ["One.", "Two."]

        said, shown = [], []
        monkeypatch.setattr(
            anki_compat, "show_tooltip", lambda text, _ms: said.append(text)
        )
        monkeypatch.setattr(anki_compat, "show_deck", shown.append)
        service.adding.done(1)
        assert shown == ["Dictation Notebook::B"]
        assert said == ["Tapes added to “Dictation Notebook::B”: 1."]
        assert seen.ended == [1] and not (tmp_path / "sounds").exists()

    def test_when_they_cannot_be_added(self, made, seen, service, tmp_path):
        ask(made, "add")
        service.adding.failed(OSError("disk full"))

        assert "disk full" in seen.topic("adding")[-1]["say"]
        assert (tmp_path / "sounds").exists()

    def test_back_drops_them_and_reads_the_deck_again(
        self, made, seen, reads, tmp_path
    ):
        ask(made, "back")

        assert seen.state()["looking"] and len(reads) == 1
        assert not (tmp_path / "sounds").exists()

    def test_closing_asks_first(self, made, seen, tmp_path):
        seen.answer = False
        made.reject()
        assert seen.ended == [] and (tmp_path / "sounds").exists()

        made.abandon()
        assert seen.ended == [0] and not (tmp_path / "sounds").exists()
        assert len(seen.questions) == 1
