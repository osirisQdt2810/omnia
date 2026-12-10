"""The real command runner: the environment a command gets inside Anki, and what a failure says.

Commands run from Anki see Anki's environment, not a terminal's: a minimal ``PATH`` when Anki
was started from the Dock, and the interpreter variables Anki's launcher may set. These run
real (tiny) Python children, so what a child receives is read back from the child itself.
"""

from __future__ import annotations

import sys

import pytest

from omnia.plugins.intelligence.smart_notes.clippers.install import commands
from omnia.plugins.intelligence.smart_notes.clippers.install.commands import (
    InstallError,
    SubprocessCommandRunner,
)

_PRINT_ENV = (
    "import os; print(os.environ.get('GIT_TERMINAL_PROMPT'), "
    "os.environ.get('PYTHONHOME'), os.environ.get('PYTHONPATH'))"
)


def _runner(**kwargs) -> SubprocessCommandRunner:
    kwargs.setdefault("environ", {"PATH": "/usr/bin"})
    return SubprocessCommandRunner(**kwargs)


class TestTheEnvironment:
    def test_the_tool_folders_a_gui_app_lacks_are_added_after_its_own(
        self, tmp_path, monkeypatch
    ):
        brew, missing = tmp_path / "brew", tmp_path / "missing"
        brew.mkdir()
        monkeypatch.setitem(
            commands._TOOL_DIRS, "darwin", (str(brew), str(missing), "/usr/bin")
        )

        env = _runner(platform="darwin").environment()

        assert env["PATH"].split(commands.os.pathsep) == ["/usr/bin", str(brew)]

    def test_git_never_waits_for_a_password(self):
        assert _runner().environment()["GIT_TERMINAL_PROMPT"] == "0"

    def test_anki_launchers_interpreter_variables_do_not_reach_a_command(
        self, monkeypatch
    ):
        monkeypatch.setenv("PYTHONHOME", "/anki/python")
        monkeypatch.setenv("PYTHONPATH", "/anki/site-packages")

        out = SubprocessCommandRunner().run_capture([sys.executable, "-c", _PRINT_ENV])

        assert out.split() == ["0", "None", "None"]


class TestFindingTheTool:
    def test_a_tool_is_run_by_its_full_path(self):
        found = _runner(which=lambda tool, path: f"/opt/tools/{tool}").resolve(
            ["git", "status"], {"PATH": "/opt/tools"}
        )

        assert found == ["/opt/tools/git", "status"]

    def test_a_tool_named_by_its_path_is_left_as_it_is(self):
        argv = [sys.executable, "-V"]

        assert _runner(which=lambda *_a, **_k: None).resolve(argv, {}) == argv

    def test_a_missing_git_is_said_by_name_with_where_to_get_it(self):
        with pytest.raises(InstallError) as caught:
            _runner(which=lambda *_a, **_k: None).run(["git", "clone", "x"])

        said = str(caught.value)
        assert "needs git" in said and "git-scm.com" in said

    def test_any_other_missing_tool_is_said_by_name(self):
        with pytest.raises(InstallError, match="needs pbcopy"):
            _runner(which=lambda *_a, **_k: None).run_stdin(["pbcopy"], "text")


class TestWhatAFailureSays:
    def test_the_whole_command_its_exit_code_and_its_last_words(self):
        script = "import sys; print('the real reason', file=sys.stderr); sys.exit(3)"

        with pytest.raises(InstallError) as caught:
            _runner().run([sys.executable, "-c", script, "--step", "fetch"])

        said = str(caught.value)
        assert "exit 3" in said and "the real reason" in said
        assert "--step fetch" in said

    def test_a_query_that_fails_says_what_it_printed_on_stderr(self):
        script = "import sys; print('no such remote', file=sys.stderr); sys.exit(128)"

        with pytest.raises(InstallError, match="no such remote"):
            _runner().run_capture([sys.executable, "-c", script])

    def test_a_command_that_cannot_start_says_why(self, tmp_path):
        with pytest.raises(InstallError, match="could not run"):
            _runner().run([str(tmp_path / "no-such-python"), "-V"])
