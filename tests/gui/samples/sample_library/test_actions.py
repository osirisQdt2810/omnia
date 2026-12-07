"""A sample pane's buttons: each flow ends by drawing the pane again, a failure said in Qt."""

from __future__ import annotations

import sys
import types

import pytest

from tests.gui.aqt_stubs import install_gui_stubs

install_gui_stubs()

from omnia.gui.samples.sample_library.actions import SampleActions  # noqa: E402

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


class _Plan:
    confirm_by_default = False

    @staticmethod
    def describe():
        return ["Update the note type “Vocab”:", "• no field, card or note is deleted"]


class _PlanningLibrary(_Library):
    """A library whose installer plans an update without a collection."""

    def installer(self, _sample):
        return types.SimpleNamespace(
            plan=lambda _col, _mode, target_name="": _Plan(),
            modes=lambda _col: (),
        )

    @staticmethod
    def installed_as(_sample):
        return "Vocab"


class TestTheUpdateConfirmation:
    @pytest.fixture
    def asked(self, monkeypatch, said) -> list[str]:
        """What the confirmation asks; it is answered No, so nothing is installed."""
        from omnia.gui.samples.sample_library import actions as module

        asked: list[str] = []
        sys.modules["aqt.utils"].askUser = (
            lambda text, **_kw: asked.append(text) or False
        )
        monkeypatch.setattr(
            module.anki_compat,
            "main_window",
            lambda: types.SimpleNamespace(col=object()),
        )
        return asked

    def _run(self, op: str, notes) -> None:
        library = _PlanningLibrary()
        panes = types.SimpleNamespace(library=library, update_notes=lambda _s: notes)
        SampleActions(
            panes, None, on_done=lambda _id: None, on_features_changed=lambda: None
        ).run(op, _SAMPLE)

    def test_update_opens_with_what_is_new_and_what_is_kept(self, asked):
        from omnia.gui.samples.sample_library.update_notes import (
            REASSURANCE,
            UpdateNotes,
        )
        from omnia.plugins.samples.sample_library.catalog import ChangeLog

        changes = ChangeLog.from_value(
            [{"version": "1.1.2", "en": ["A pause before the audio."], "vi": ["Dừng."]}]
        ).entries

        self._run("update", UpdateNotes(changes))

        (text,) = asked
        assert text.startswith(
            "What's new:\n1.1.2\n• A pause before the audio.\n"
            f"{REASSURANCE}\n\nUpdate the note type “Vocab”:"
        )
        assert text.endswith("Go ahead?")

    def test_update_of_a_sample_not_installed_by_the_library_says_only_the_plan(
        self, asked
    ):
        self._run("update", None)

        (text,) = asked
        assert text.startswith("Update the note type “Vocab”:")
