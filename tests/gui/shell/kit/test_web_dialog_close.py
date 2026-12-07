"""A window whose page saves as it changes asks the page to save before it closes.

Closing by the title bar, by Esc or by the page's Close all reach the same door: the window
stays until the page says it has saved what it held (its ``close`` op calls ``close_now``), or
until :attr:`WebDialog.SAVE_WAIT_MS` passes. No Qt here: the dialog is built with ``__new__``
and the Qt base's own close and reject are recorded.
"""

from __future__ import annotations

import pytest

from tests.gui.aqt_stubs import install_gui_stubs

install_gui_stubs()

from omnia.gui.shell.kit import web_dialog  # noqa: E402
from omnia.gui.shell.kit.web_dialog import WebDialog  # noqa: E402


class _Timer:
    """A single-shot timer the test fires by hand."""

    made: list[_Timer] = []

    def __init__(self, _parent) -> None:
        self.started: int | None = None
        self.stopped = False
        self.timeout = self
        self._slot = None
        _Timer.made.append(self)

    def setSingleShot(self, _on: bool) -> None:
        pass

    def connect(self, slot) -> None:
        self._slot = slot

    def start(self, ms: int) -> None:
        self.started = ms

    def stop(self) -> None:
        self.stopped = True

    def fire(self) -> None:
        self._slot()


class _Event:
    def __init__(self) -> None:
        self.ignored = False

    def ignore(self) -> None:
        self.ignored = True


@pytest.fixture
def window(monkeypatch):
    _Timer.made.clear()
    monkeypatch.setattr(web_dialog, "QTimer", _Timer)
    base: list[str] = []
    monkeypatch.setattr(
        web_dialog.QDialog,
        "closeEvent",
        lambda self, evt: base.append("closed"),
        raising=False,
    )
    monkeypatch.setattr(
        web_dialog.QDialog,
        "reject",
        lambda self: base.append("rejected"),
        raising=False,
    )
    dialog = WebDialog.__new__(WebDialog)
    dialog._save_before_close = "save();"
    dialog._may_close = False
    dialog._close_timer = None
    dialog.ran = []
    dialog.eval_js = dialog.ran.append
    dialog._cleanup_web = lambda: base.append("cleaned")
    dialog.deleteLater = lambda: None
    dialog.windowTitle = lambda: "test"
    # What closing reaches in Qt: the close event, as the title bar sends it.
    dialog.close = lambda: dialog.closeEvent(_Event())
    dialog.base = base
    return dialog


class TestClosingAWindowThatSavesAsItChanges:
    def test_the_title_bar_asks_the_page_to_save_and_keeps_the_window(self, window):
        event = _Event()

        window.closeEvent(event)

        assert event.ignored
        assert window.ran == ["save();"]
        assert window.base == []

    def test_esc_asks_the_page_too(self, window):
        window.reject()

        assert window.ran == ["save();"]
        assert window.base == []

    def test_a_second_close_while_saving_does_not_ask_again(self, window):
        window.closeEvent(_Event())
        window.reject()

        assert window.ran == ["save();"]
        assert len(_Timer.made) == 1

    def test_the_page_saying_it_saved_closes_the_window(self, window):
        window.closeEvent(_Event())

        window.close_now()

        assert window.base == ["cleaned", "closed"]
        assert _Timer.made[0].stopped

    def test_a_page_that_never_answers_is_closed_anyway(self, window):
        window.closeEvent(_Event())
        timer = _Timer.made[0]

        assert timer.started == WebDialog.SAVE_WAIT_MS
        timer.fire()

        assert window.base == ["cleaned", "closed"]


class TestAWindowWithNothingToSave:
    def test_it_closes_at_once(self, window):
        window._may_close = True

        window.closeEvent(_Event())
        window.reject()

        assert window.ran == []
        assert window.base == ["cleaned", "closed", "rejected"]
