"""A sample pane's buttons: each flow ends by drawing the pane again, a failure said in Qt."""

from __future__ import annotations

import sys
import types

import pytest

from tests.gui.aqt_stubs import install_gui_stubs

install_gui_stubs()

from omnia.gui.sample_library.actions import SampleActions  # noqa: E402

_SAMPLE = types.SimpleNamespace(id="vocab", title="Vocab", tools={})


class _Library:
    def __init__(self, fail: bool = False) -> None:
        self.fail = fail
        self.calls: list[str] = []

    def mark_installed(self, sample):
        self.calls.append("mark")
        if self.fail:
            raise OSError("disk full")

    def tool_plan(self, _sample):
        return []

    @staticmethod
    def conflicts(_actions):
        return []

    def install_tools(self, _sample, _actions, *, replace):
        self.calls.append("tools")
        return types.SimpleNamespace(
            lines=lambda: ["Tools installed."], loads_tools=True
        )


@pytest.fixture
def said(monkeypatch) -> list[tuple[str, str]]:
    """What the flows say in Qt's message boxes."""
    said: list[tuple[str, str]] = []
    utils = types.ModuleType("aqt.utils")
    utils.showInfo = lambda text, **_kw: said.append(("info", text))
    utils.showWarning = lambda text, **_kw: said.append(("warning", text))
    monkeypatch.setitem(sys.modules, "aqt.utils", utils)
    return said


def _actions(
    library: _Library, done: list, restarted: list, tools: list | None = None
) -> SampleActions:
    return SampleActions(
        types.SimpleNamespace(library=library),
        None,
        on_done=done.append,
        on_features_changed=lambda: restarted.append(True),
        on_tools_written=lambda: (tools if tools is not None else []).append(True),
    )


class TestTheButtons:
    def test_mark_as_installed_records_restarts_and_draws_the_pane_again(self, said):
        library, done, restarted = _Library(), [], []

        _actions(library, done, restarted).run("mark", _SAMPLE)

        assert library.calls == ["mark"]
        assert (done, restarted, said) == (["vocab"], [True], [])

    def test_a_record_that_cannot_be_written_is_said_and_changes_nothing(self, said):
        library, done, restarted = _Library(fail=True), [], []

        _actions(library, done, restarted).run("mark", _SAMPLE)

        assert done == [] and restarted == []
        assert said[0][0] == "warning" and "disk full" in said[0][1]

    def test_install_tools_copies_them_and_says_what_it_did(self, said):
        library, done, restarted, tools = _Library(), [], [], []

        _actions(library, done, restarted, tools).run("tools", _SAMPLE)

        assert library.calls == ["tools"]
        assert said == [("info", "Tools installed.")] and done == ["vocab"]
        # Smart Notes is started again so it loads them: no restart of Anki is asked for.
        assert tools == [True]

    def test_an_unknown_button_does_nothing(self, said):
        library, done, restarted = _Library(), [], []

        _actions(library, done, restarted).run("delete", _SAMPLE)

        assert (library.calls, done, said) == ([], [], [])
