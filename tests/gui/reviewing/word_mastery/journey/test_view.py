"""The journey preview's page: what its bar shows (journey.view).

There is no Qt here, so every Qt name the page uses is a recorder: what is checked is what the
page asked of its widgets.
"""

from __future__ import annotations

from typing import Any

import pytest

from tests.gui.aqt_stubs import install_gui_stubs

install_gui_stubs()

from omnia.gui.reviewing.word_mastery.journey import view as view_module  # noqa: E402
from omnia.gui.reviewing.word_mastery.journey.fsrs import Grade  # noqa: E402


class _Qt:
    """Any Qt object or name: every attribute is another one, and calls on it are recorded."""

    def __init__(self, path: str = "Qt", owner: Any = None) -> None:
        self.path = path
        self._owner = owner
        self.calls: list[tuple[str, tuple[Any, ...]]] = []

    def __getattr__(self, name: str) -> _Qt:
        if name.startswith("__"):
            raise AttributeError(name)
        return _Qt(f"{self.path}.{name}", owner=self)

    def __call__(self, *args: Any) -> _Qt:
        if self._owner is not None:
            name = self.path.rsplit(".", 1)[-1]
            self._owner.calls.append((name, tuple(getattr(a, "path", a) for a in args)))
        return _Qt(f"{self.path}()")

    def __radd__(self, other: str) -> str:
        return other + self.path


@pytest.fixture
def page(monkeypatch) -> Any:
    """A page built on recorders, with the card view Anki would give it."""
    for name in (
        "QHBoxLayout",
        "QKeySequence",
        "QLabel",
        "QPushButton",
        "QShortcut",
        "QVBoxLayout",
    ):
        monkeypatch.setattr(view_module, name, lambda *_a, _n=name: _Qt(_n))
    monkeypatch.setattr(view_module, "Qt", _Qt())
    monkeypatch.setattr(view_module, "hint_label", lambda *_a: _Qt("hint"))
    monkeypatch.setattr(view_module.anki_compat, "card_webview", lambda *_a: _Qt("web"))
    base = view_module.JourneyView.__mro__[1]
    monkeypatch.setattr(base, "__init__", lambda self, *_a: None, raising=False)
    return view_module.JourneyView(
        None,
        on_back=lambda: None,
        on_flip=lambda: None,
        on_grade=lambda _g: None,
        on_undo=lambda: None,
        on_next=lambda: None,
        card_of=lambda: None,
        on_message=lambda _m: None,
    )


def _texts(widget: _Qt) -> list[Any]:
    return [args[0] for name, args in widget.calls if name == "setText"]


class TestTheTitle:
    def test_the_notes_title_is_shown_as_plain_text(self, page):
        # strip_markup decodes "&lt;b&gt;", so a title may hold a literal "<b>" Qt would
        # otherwise draw as bold.
        assert ("setTextFormat", ("Qt.TextFormat.PlainText",)) in page._title.calls


def _show(page, happened="", can_undo=False, replay=False):
    page.show_step(
        title="resilient",
        info="",
        happened=happened,
        why="",
        can_undo=can_undo,
        replay=replay,
    )


class TestTheNextNoteButton:
    @pytest.mark.parametrize(
        ("replay", "label"), [(False, "Next note →"), (True, "Restart ↺")]
    )
    def test_it_says_where_it_leads(self, page, replay, label):
        _show(page, replay=replay)

        assert _texts(page._next) == [label]


class TestWhatHappenedAndUndo:
    def test_the_line_shows_only_after_an_answer_and_undo_with_it(self, page):
        _show(page)
        _show(page, happened="Good → S = 2.3 d → up to cue", can_undo=True)

        assert ("setVisible", (False,)) in page._happened.calls
        assert page._happened.calls[-1] == ("setVisible", (True,))
        assert [a for n, a in page._undo.calls if n == "setEnabled"] == [
            (False,),
            (True,),
        ]


class TestTheGrades:
    def test_they_show_on_the_back_with_their_waits_and_keys(self, page):
        waits = {
            Grade.AGAIN: "1m",
            Grade.HARD: "6m",
            Grade.GOOD: "10m",
            Grade.EASY: "8d",
        }

        page.show_grades(waits)

        assert [_texts(page._grades[g])[-1] for g in Grade] == [
            "Again  1m",
            "Hard  6m",
            "Good  10m",
            "Easy  8d",
        ]
        assert all(
            b.calls[-1] == ("setVisible", (True,)) for b in page._grades.values()
        )
        assert all(k.calls[-1] == ("setEnabled", (True,)) for k in page._grade_keys)

    def test_on_the_front_they_and_their_keys_are_gone(self, page):
        # The page starts on a front: 1-4 must reach the typing box, not grade.
        assert all(
            b.calls[-1] == ("setVisible", (False,)) for b in page._grades.values()
        )
        assert all(k.calls[-1] == ("setEnabled", (False,)) for k in page._grade_keys)
        assert len(page._grade_keys) == 4
