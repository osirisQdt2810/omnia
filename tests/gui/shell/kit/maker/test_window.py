"""The window: what it asks before it closes, what a dropped file is, and the settings."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from tests.gui.shell.kit.maker.shown import headless

from omnia.core.components import services  # isort: skip
from omnia.gui.shell.kit.maker import MakerLook, MakerWindow  # isort: skip
from omnia.gui.shell.kit.maker import window as maker_window  # isort: skip


class _Window(MakerWindow):
    question = ""

    def __init__(self) -> None:
        super().__init__(
            None,
            title="x",
            look=MakerLook("x", "", "", "#000"),
            handlers={},
            size=(1, 1),
            minimum=(1, 1),
        )
        self.freed = 0

    def lost(self) -> str:
        return self.question

    def let_go(self) -> None:
        super().let_go()
        self.freed += 1
        self.question = ""


@pytest.fixture
def seen(monkeypatch):
    return headless(monkeypatch)


class TestClosing:
    def test_with_nothing_to_lose_it_closes_at_once(self, seen):
        window = _Window()

        window.reject()

        assert seen.questions == [] and seen.ended == [0] and window.freed == 1

    def test_it_asks_first_and_stays_when_the_answer_is_no(self, seen):
        window, seen.answer = _Window(), False
        window.question = "Lose them?"

        window.reject()
        assert (
            seen.questions == ["Lose them?"] and seen.ended == [] and not window.freed
        )

        seen.answer = True
        window.reject()
        assert seen.ended == [0] and window.freed == 1

    def test_the_title_bar_asks_the_same_before_the_page_goes(self, seen, monkeypatch):
        window, seen.answer = _Window(), False
        window.question = "Lose them?"
        closed = []
        monkeypatch.setattr(
            maker_window.WebDialog, "closeEvent", lambda *_: closed.append(True)
        )
        event = SimpleNamespace(ignore=lambda: closed.append("ignored"))

        window.closeEvent(event)
        assert closed == ["ignored"]

        seen.answer = True
        window.closeEvent(event)
        assert closed == ["ignored", True]

    def test_a_closing_profile_asks_nothing(self, seen):
        window = _Window()
        window.question = "Lose them?"

        window.abandon()

        assert seen.questions == [] and seen.ended == [0]

    def test_a_closed_window_tells_its_page_nothing_and_runs_nothing(self, seen):
        window, ran = _Window(), []
        window.reject()

        window.show_state({"step": "x"})
        window.tell("still", 1)
        window.later(lambda: ran.append(True))

        assert seen.told == [] and ran == []


class TestTheSettings:
    def test_it_looks_again_once_they_are_closed(self, seen):
        done: list = []
        services.provide("omnia.settings", lambda pane: done.append(pane))
        try:
            _Window().open_settings("sample:x", lambda: done.append("back"))
        finally:
            services.revoke("omnia.settings")

        assert done == ["sample:x", "back"]


class _Kinds:
    DragEnter, DragMove, DragLeave, Drop, Other = range(5)


def _event(kind, *paths):
    urls = [
        SimpleNamespace(isLocalFile=lambda p=p: bool(p), toLocalFile=lambda p=p: str(p))
        for p in paths
    ]
    event = SimpleNamespace(
        taken=None, mimeData=lambda: SimpleNamespace(urls=lambda: urls)
    )
    event.type = lambda: kind
    event.ignore = lambda: setattr(event, "taken", False)
    event.acceptProposedAction = lambda: setattr(event, "taken", True)
    return event


@pytest.fixture
def drop(monkeypatch):
    monkeypatch.setattr(maker_window, "QEvent", SimpleNamespace(Type=_Kinds))
    drop = maker_window.FileDrop.__new__(maker_window.FileDrop)
    drop.told = []
    drop._over = lambda on: drop.told.append(on)
    drop._dropped = lambda path: drop.told.append(path)
    return drop


class TestAFileDropped:
    def test_it_is_told_over_the_page_then_handed_over(self, drop, tmp_path):
        film = tmp_path / "a film.mkv"
        film.write_bytes(b"x")

        for kind in (_Kinds.DragEnter, _Kinds.DragMove, _Kinds.Drop):
            event = _event(kind, film)
            assert drop.eventFilter(None, event) is True and event.taken is True

        assert drop.told == [True, False, film]

    def test_a_folder_a_link_and_text_are_not_taken(self, drop, tmp_path):
        for paths in ((tmp_path,), ("",), ()):
            event = _event(_Kinds.Drop, *paths)
            assert drop.eventFilter(None, event) is True and event.taken is False

        assert drop.told == []

    def test_what_leaves_is_over_it_no_more_and_the_rest_is_the_pages(self, drop):
        assert drop.eventFilter(None, _event(_Kinds.DragLeave)) is True
        assert drop.eventFilter(None, _event(_Kinds.Other)) is False
        assert drop.told == [False]
