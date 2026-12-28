"""A sample pane's buttons: each flow ends by drawing the pane again, a failure said in Qt."""

from __future__ import annotations

import sys
import types

import pytest

from tests.gui.aqt_stubs import install_gui_stubs

install_gui_stubs()

from omnia.gui.samples.library.actions import SampleActions  # noqa: E402

_SAMPLE = types.SimpleNamespace(id="vocab", title="Vocab", tools={}, is_bundle=False)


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


class TestAFeaturesButton:
    @pytest.mark.parametrize("runs", [True, False])
    def test_it_presses_the_feature_and_says_when_it_is_off(self, monkeypatch, runs):
        from omnia.core.system import anki_compat

        pressed, shown = [], []
        feature = types.SimpleNamespace(
            name="Add a Film", press=lambda parent: pressed.append(parent) or runs
        )
        monkeypatch.setattr(anki_compat, "show_tooltip", shown.append)
        actions = _actions(_Library(), [], [])
        actions._panes.feature = {"add_film": feature}.get

        actions.run("feature:add_film", _SAMPLE)
        actions.run("feature:gone", _SAMPLE)
        actions.run("second:gone", _SAMPLE)

        assert pressed == [None]
        assert bool(shown) is not runs


class _Plan:
    confirm_by_default = False
    needs_backup = False

    def __init__(self, mode=None) -> None:
        self.mode = mode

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
        from omnia.gui.samples.library import actions as module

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
        from omnia.gui.samples.library.update_notes import (
            REASSURANCE,
            UpdateNotes,
        )
        from omnia.plugins.samples.library.catalog import ChangeLog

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


class _Op:
    """A synchronous ``CollectionOp``: runs at once, then its success or failure."""

    fail_on: set = set()

    def __init__(self, *, parent=None, op=None) -> None:
        self._op = op
        self._ok = self._bad = None

    def success(self, cb):
        self._ok = cb
        return self

    def failure(self, cb):
        self._bad = cb
        return self

    def run_in_background(self, **_kw):
        try:
            changes = self._op("col")
        except RuntimeError as exc:
            self._bad(exc)
            return
        self._ok(changes)


class _Member:
    def __init__(self, sample_id: str, fail: bool = False) -> None:
        self.id = sample_id
        self.title = sample_id.title()
        self.tools = {}
        self.is_bundle = False
        self.fail = fail


class _BundleLibrary:
    """Members planned, applied and finished, every call recorded."""

    def __init__(self, members, *, new: bool = False) -> None:
        self._members = members
        self._new = new
        self.calls: list[str] = []

    def members(self, _bundle):
        return list(self._members)

    def member_steps(self, _bundle, _statuses):
        from omnia.plugins.samples.library.install.coordinator import MemberStep
        from omnia.plugins.samples.library.install.installer import InstallMode

        mode = InstallMode.CREATE if self._new else InstallMode.UPDATE
        return [MemberStep(m, mode, m.title) for m in self._members]

    def installer(self, member):
        calls = self.calls

        def apply(_col, _plan):
            calls.append(f"apply:{member.id}")
            if member.fail:
                raise RuntimeError("disk full")
            return "changes"

        return types.SimpleNamespace(
            plan=lambda _col, mode, target_name="": _Plan(mode), apply=apply
        )

    def tool_plan(self, _sample):
        return []

    @staticmethod
    def conflicts(_actions):
        return []

    def finish(self, member, _plan, _actions, *, replace):
        self.calls.append(f"finish:{member.id}")
        return types.SimpleNamespace(
            lines=lambda: [f"{member.title} in."], loads_tools=False
        )

    def refresh_derived_fields(self, _member, _plan):
        return False

    def finish_bundle(self, bundle, reports):
        self.calls.append(f"bundle:{len(reports)}")
        return types.SimpleNamespace(lines=lambda: ["“Prep” is ready."])

    def mark_installed(self, member):
        self.calls.append(f"mark:{member.id}")

    def record_bundle(self, _bundle):
        self.calls.append("record")


_BUNDLE = types.SimpleNamespace(id="prep", title="Prep", tools={}, is_bundle=True)


class TestABundle:
    @pytest.fixture
    def asked(self, monkeypatch, said) -> list[str]:
        from omnia.gui.samples.library import actions as module

        asked: list[str] = []
        sys.modules["aqt.utils"].askUser = (
            lambda text, **_kw: asked.append(text) or True
        )
        operations = types.ModuleType("aqt.operations")
        operations.CollectionOp = _Op
        monkeypatch.setitem(sys.modules, "aqt.operations", operations)
        monkeypatch.setattr(
            module.anki_compat,
            "main_window",
            lambda: types.SimpleNamespace(col=object()),
        )
        return asked

    def _actions(self, library, done, statuses=None, notes=None):
        panes = types.SimpleNamespace(
            library=library,
            update_notes=lambda _s: notes,
            member_statuses=lambda _b: statuses or {},
        )
        return SampleActions(
            panes, None, on_done=done.append, on_features_changed=lambda: None
        )

    def test_update_confirms_once_then_installs_every_member_in_order(
        self, asked, said
    ):
        library, done = _BundleLibrary([_Member("quiz"), _Member("speak")]), []

        self._actions(library, done).run("update", _BUNDLE)

        (question,) = asked
        assert "Quiz:" in question and "Speak:" in question
        assert library.calls == [
            "apply:quiz",
            "finish:quiz",
            "apply:speak",
            "finish:speak",
            "bundle:2",
        ]
        assert said == [("info", "“Prep” is ready.")] and done == ["prep"]

    @pytest.mark.parametrize("new", [True, False])
    def test_what_is_new_is_said_to_who_had_it_before(self, asked, said, new):
        """The first install listed every version since 1.0, two screens of them, and that
        "Update" keeps your notes."""
        from omnia.gui.samples.library.update_notes import UpdateNotes
        from omnia.plugins.samples.library.catalog import ChangeLog

        changes = ChangeLog.from_value(
            [{"version": "1.1.2", "en": ["A pause before the audio."], "vi": ["Dừng."]}]
        ).entries
        library = _BundleLibrary([_Member("quiz"), _Member("speak")], new=new)

        self._actions(library, [], notes=UpdateNotes(changes)).run("install", _BUNDLE)

        (question,) = asked
        assert question.startswith("Quiz:" if new else "What's new:\n1.1.2\n")

    def test_a_member_failing_stops_the_chain_and_records_no_bundle(self, asked, said):
        library = _BundleLibrary([_Member("quiz"), _Member("speak", fail=True)])
        done: list = []

        self._actions(library, done).run("install", _BUNDLE)

        assert library.calls == ["apply:quiz", "finish:quiz", "apply:speak"]
        assert said[0][0] == "warning" and "disk full" in said[0][1]
        assert done == ["prep"]

    def test_mark_records_the_members_already_here_and_the_bundle(self, asked):
        from omnia.plugins.samples.library.install.ledger import SampleStatus

        library, done = _BundleLibrary([_Member("quiz"), _Member("speak")]), []
        statuses = {
            "quiz": SampleStatus.IN_COLLECTION,
            "speak": SampleStatus.NOT_INSTALLED,
        }

        self._actions(library, done, statuses).run("mark", _BUNDLE)

        assert library.calls == ["mark:quiz", "record"] and done == ["prep"]
