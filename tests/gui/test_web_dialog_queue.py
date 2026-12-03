"""Scripts pushed while a page loads wait for it (WebDialog.eval_js / _on_load_finished)."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from aqt_stubs import install_gui_stubs  # noqa: E402


class _FakeWeb:
    def __init__(self) -> None:
        self.ran: list[str] = []

    def eval(self, js: str) -> None:
        self.ran.append(js)

    def evalWithCallback(self, js: str, cb) -> None:  # noqa: N802 (Qt name)
        pass


def _dialog(monkeypatch):
    install_gui_stubs()
    import aqt.qt

    from omnia.gui.web_dialog import WebDialog

    monkeypatch.setattr(aqt.qt.sip, "isdeleted", lambda _obj: False, raising=False)

    dialog = WebDialog.__new__(WebDialog)
    dialog._web = _FakeWeb()
    dialog._web_cleaned = False
    dialog._loading = False
    dialog._pending_js = []
    dialog.windowTitle = lambda: "test"
    return dialog


class TestScriptsWaitForTheirPage:
    def test_a_script_sent_while_loading_runs_once_the_page_is_there(self, monkeypatch):
        dialog = _dialog(monkeypatch)
        dialog._loading = True

        dialog.eval_js("a()")
        dialog.eval_js("b()")
        assert dialog._web.ran == []

        dialog._on_load_finished(True)
        assert dialog._web.ran[:2] == ["a()", "b()"]

    def test_a_script_on_a_loaded_page_runs_at_once(self, monkeypatch):
        dialog = _dialog(monkeypatch)

        dialog.eval_js("c()")

        assert dialog._web.ran == ["c()"]
