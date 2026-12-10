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


class TestTheNextButton:
    @pytest.mark.parametrize(
        ("last", "replay", "label"),
        [
            (False, False, "Next →"),
            (True, False, "Next note →"),
            (True, True, "Restart ↺"),
        ],
    )
    def test_it_says_where_it_leads(self, page, last, replay, label):
        page.show_step(title="resilient", info="", why="", last=last, replay=replay)

        assert _texts(page._next) == [label]
