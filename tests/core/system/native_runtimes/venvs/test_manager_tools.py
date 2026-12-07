"""Tests for what a managed server runtime needs besides serving: admin tools, stop, logs.

omnia-infer (the Assistant's local model runtime) is a server runtime whose install runs several
admin commands in its venv (``init``, ``engines fetch``, ``token adopt`` with the token on
stdin), whose data lives in ``{home}``, whose serve command takes a ``{mode}``, which the
learner can stop without uninstalling, and whose log the row shows. The manager side of each is
pinned here with the fake runner; the real ``SubprocessRunner`` streaming and log redirection
run against ``sys.executable``, so they hold on Windows, macOS and Linux alike.
"""

from __future__ import annotations

import sys
import time
from pathlib import Path
from typing import Any

import pytest

from omnia.core.providers.errors import ProviderError
from omnia.core.system.native_runtimes.venvs import (
    NativeRuntimeManager,
    NativeRuntimeSpec,
    SubprocessRunner,
)
from tests.core.system.native_runtimes.venvs.test_manager import (
    _FakeProc,
    _FakeProcessRunner,
    _mark_installed,
    _server_spec,
)


def _llm_spec(**overrides: Any) -> NativeRuntimeSpec:
    """A server spec shaped like omnia-infer's: {home}, {mode}, a log."""
    kwargs: dict[str, Any] = {
        "name": "omnia_infer",
        "section": "llm",
        "label": "omnia-infer (local)",
        "pip_packages": ("omnia-infer",),
        "mode": "server",
        "server_argv": (
            "{python}",
            "-m",
            "omnia_infer",
            "serve",
            "--home",
            "{home}",
            "--mode",
            "{mode}",
            "--host",
            "{host}",
            "--port",
            "{port}",
            "--exit-with-stdin",
        ),
        "port": 8765,
        "log_name": "gateway.log",
    }
    kwargs.update(overrides)
    return NativeRuntimeSpec(**kwargs)


def _installed(tmp_path: Path, spec: NativeRuntimeSpec, **runner_kwargs: Any):
    runner = _FakeProcessRunner(**runner_kwargs)
    manager = NativeRuntimeManager(tmp_path, runner)
    _mark_installed(manager, spec)
    return manager, runner


class TestRunTool:
    def test_runs_an_admin_command_of_a_server_runtime_with_stdin(self, tmp_path):
        spec = _llm_spec()
        manager, runner = _installed(tmp_path, spec)
        runner.streaming_output = b'{"step": "token"}\n'

        code, output = manager.run_tool(
            spec,
            [
                "{python}",
                "-m",
                "omnia_infer",
                "token",
                "adopt",
                "omnia",
                "--home",
                "{home}",
            ],
            stdin=b"s3cret-token",
        )

        assert (code, output) == (0, b'{"step": "token"}\n')
        assert runner.streaming_calls == [
            [
                str(manager.venv_python(spec)),
                "-m",
                "omnia_infer",
                "token",
                "adopt",
                "omnia",
                "--home",
                str(tmp_path / "omnia_infer" / "home"),
            ]
        ]
        assert runner.streaming_inputs == [b"s3cret-token"]
        # The secret travels on stdin only.
        assert all("s3cret-token" not in arg for arg in runner.streaming_calls[0])

    def test_each_output_line_reaches_on_line(self, tmp_path):
        spec = _llm_spec()
        manager, runner = _installed(tmp_path, spec)
        runner.streaming_output = b'{"pct": 10}\n{"pct": 100}\n'
        lines: list[str] = []

        manager.run_tool(
            spec, ["{bin}/omnia-infer", "models", "fetch"], on_line=lines.append
        )

        assert lines == ['{"pct": 10}', '{"pct": 100}']

    def test_a_failing_command_returns_its_code(self, tmp_path):
        spec = _llm_spec()
        manager, runner = _installed(tmp_path, spec)
        runner.streaming_code = 3

        assert manager.run_tool(spec, ["{python}", "-V"])[0] == 3

    def test_requires_the_runtime_to_be_installed(self, tmp_path):
        runner = _FakeProcessRunner()
        manager = NativeRuntimeManager(tmp_path, runner)

        with pytest.raises(ProviderError, match="isn't installed"):
            manager.run_tool(_llm_spec(), ["{python}", "-V"])

        assert runner.streaming_calls == []

    def test_a_command_that_cannot_start_is_a_provider_error(self, tmp_path):
        spec = _llm_spec()
        manager, runner = _installed(tmp_path, spec)

        def _missing(*args, **kwargs):
            raise FileNotFoundError(2, "No such file or directory")

        runner.run_streaming = _missing  # type: ignore[method-assign]

        with pytest.raises(ProviderError, match="could not run"):
            manager.run_tool(spec, ["{bin}/omnia-infer", "init"])


class TestRunToolHomeAndCancel:
    def test_the_home_folder_exists_before_the_command_runs(self, tmp_path):
        spec = _llm_spec()
        manager, _ = _installed(tmp_path, spec)
        assert not manager.home_dir(spec).exists()

        manager.run_tool(spec, ["{python}", "-m", "omnia_infer", "capabilities"])

        assert manager.home_dir(spec).is_dir()

    def test_the_cancel_check_reaches_the_runner(self, tmp_path):
        spec = _llm_spec()
        manager, runner = _installed(tmp_path, spec)

        def check() -> bool:
            return False

        manager.run_tool(spec, ["{python}", "-V"], cancelled=check)

        assert runner.streaming_cancels == [check]

    def test_an_unfilled_placeholder_is_refused_before_anything_runs(self, tmp_path):
        spec = _llm_spec()
        manager, runner = _installed(tmp_path, spec)

        with pytest.raises(ValueError, match=r"\{mode\}"):
            manager.run_tool(spec, ["{python}", "serve", "--mode", "{mode}"])

        assert runner.streaming_calls == []


class TestPlaceholders:
    def test_home_and_extra_placeholders_fill_the_server_argv(self, tmp_path):
        spec = _llm_spec()
        manager, runner = _installed(tmp_path, spec, listening=[False, True])

        assert manager.ensure_running(spec, extra={"mode": "gpu"}) == (
            "127.0.0.1",
            8765,
        )

        argv = runner.popen_calls[0]
        assert argv[argv.index("--home") + 1] == str(manager.home_dir(spec))
        assert argv[argv.index("--mode") + 1] == "gpu"
        assert argv[argv.index("--port") + 1] == "8765"
        assert not any("{" in arg for arg in argv)

    def test_extra_never_overrides_a_built_in_placeholder(self, tmp_path):
        spec = _llm_spec()
        manager, runner = _installed(tmp_path, spec, listening=[False, True])

        manager.ensure_running(spec, extra={"mode": "cpu", "port": "1", "home": "/x"})

        argv = runner.popen_calls[0]
        assert argv[argv.index("--port") + 1] == "8765"
        assert argv[argv.index("--home") + 1] == str(manager.home_dir(spec))

    def test_a_missing_extra_is_refused_and_nothing_is_started(self, tmp_path):
        spec = _llm_spec()
        manager, runner = _installed(tmp_path, spec, listening=[False, True])

        with pytest.raises(ValueError, match=r"\{mode\}"):
            manager.ensure_running(spec)

        assert runner.popen_calls == []

    def test_a_substituted_value_is_never_expanded_again(self, tmp_path):
        spec = _llm_spec()
        manager, runner = _installed(tmp_path, spec, listening=[False, True])

        manager.ensure_running(spec, extra={"mode": "{python}"})

        argv = runner.popen_calls[0]
        assert argv[argv.index("--mode") + 1] == "{python}"

    def test_the_port_argument_wins_over_the_spec(self, tmp_path):
        spec = _llm_spec()
        manager, runner = _installed(tmp_path, spec, listening=[False, True])

        assert manager.ensure_running(spec, extra={"mode": "cpu"}, port=9123) == (
            "127.0.0.1",
            9123,
        )
        argv = runner.popen_calls[0]
        assert argv[argv.index("--port") + 1] == "9123"
        assert runner.is_listening_calls[0] == ("127.0.0.1", 9123)

    def test_home_is_inside_the_venv(self, tmp_path):
        manager = NativeRuntimeManager(tmp_path, _FakeProcessRunner())
        spec = _llm_spec()

        assert manager.home_dir(spec) == manager.venv_dir(spec) / "home"

    def test_a_cli_runtime_can_use_home(self, tmp_path):
        spec = NativeRuntimeSpec(
            name="tool",
            section="tts",
            label="Tool",
            pip_packages=("tool",),
            mode="cli",
            cli_argv=("{python}", "-m", "tool", "--home", "{home}"),
        )
        manager, runner = _installed(tmp_path, spec)

        manager.run_in_venv(spec, ["go"])

        assert runner.run_calls[0][-2:] == [str(manager.home_dir(spec)), "go"]


class TestStop:
    def test_stop_terminates_the_tracked_server_and_keeps_the_venv(self, tmp_path):
        spec = _llm_spec()
        proc = _FakeProc()
        manager, runner = _installed(tmp_path, spec, listening=[False, True], proc=proc)
        manager.ensure_running(spec, extra={"mode": "cpu"})

        manager.stop(spec)

        assert runner.terminated == [proc]
        assert manager.is_installed(spec)

    def test_stop_without_a_tracked_server_does_nothing(self, tmp_path):
        manager, runner = _installed(tmp_path, _llm_spec())

        manager.stop(_llm_spec())

        assert runner.terminated == []

    def test_a_stopped_server_is_started_again_by_ensure_running(self, tmp_path):
        spec = _llm_spec()
        manager, runner = _installed(
            tmp_path, spec, listening=[False, True, False, True]
        )
        manager.ensure_running(spec, extra={"mode": "cpu"})
        manager.stop(spec)

        manager.ensure_running(spec, extra={"mode": "cpu"})

        assert len(runner.popen_calls) == 2

    def test_stop_only_touches_its_own_runtime(self, tmp_path):
        llm, tts = _llm_spec(), _server_spec(port=8298)
        manager, runner = _installed(tmp_path, llm, listening=[False, True] * 2)
        _mark_installed(manager, tts)
        manager.ensure_running(llm, extra={"mode": "cpu"})
        manager.ensure_running(tts)

        manager.stop(llm)

        assert len(runner.terminated) == 1
        manager.shutdown_all()
        assert len(runner.terminated) == 2  # the TTS server was still tracked


class TestServerLog:
    def test_a_spec_with_a_log_name_sends_its_output_to_the_log(self, tmp_path):
        spec = _llm_spec()
        manager, runner = _installed(tmp_path, spec, listening=[False, True])

        manager.ensure_running(spec, extra={"mode": "cpu"})

        log = manager.log(spec)
        assert log is not None
        assert runner.popen_logs == [manager.venv_dir(spec) / "logs" / "gateway.log"]
        assert log.path.parent.is_dir()

    def test_each_start_keeps_the_previous_run(self, tmp_path):
        spec = _llm_spec()
        manager, _ = _installed(tmp_path, spec, listening=[False, True])
        log = manager.log(spec)
        assert log is not None
        log.path.parent.mkdir(parents=True)
        log.path.write_text("the run that crashed\n")

        manager.ensure_running(spec, extra={"mode": "cpu"})

        previous = log.path.with_name("gateway.log.1")
        assert previous.read_text() == "the run that crashed\n"

    def test_a_spec_without_a_log_name_keeps_discarding_output(self, tmp_path):
        spec = _server_spec()
        manager, runner = _installed(tmp_path, spec, listening=[False, True])

        manager.ensure_running(spec)

        assert manager.log(spec) is None
        assert runner.popen_logs == [None]

    @pytest.mark.parametrize("bad", ["logs/gateway.log", "..", "a\\b.log"])
    def test_log_name_must_be_a_bare_file_name(self, bad):
        if bad == "a\\b.log" and sys.platform != "win32":
            pytest.skip("a backslash is an ordinary file-name character on POSIX")
        with pytest.raises(ValueError, match="log_name"):
            _llm_spec(log_name=bad)


class TestSubprocessRunnerStreaming:
    """The real runner, against the interpreter running the tests."""

    def test_lines_arrive_in_order_and_stdin_is_read(self):
        script = (
            "import sys\n"
            "secret = sys.stdin.read()\n"
            "print('first')\n"
            "print('got', len(secret))\n"
            "print('err', file=sys.stderr)\n"
        )
        lines: list[str] = []

        code, output = SubprocessRunner().run_streaming(
            [sys.executable, "-c", script], input=b"abcd", on_line=lines.append
        )

        assert code == 0
        assert lines[:2] == ["first", "got 4"]
        assert "err" in lines
        assert b"got 4" in output

    def test_the_exit_code_is_returned(self):
        code, _ = SubprocessRunner().run_streaming(
            [sys.executable, "-c", "raise SystemExit(7)"]
        )

        assert code == 7

    def test_a_raising_callback_does_not_leave_the_child_running(self):
        def _boom(line: str) -> None:
            raise RuntimeError("stop reading")

        script = "import time\nprint('x', flush=True)\ntime.sleep(60)\n"
        started = time.monotonic()
        with pytest.raises(RuntimeError, match="stop reading"):
            SubprocessRunner().run_streaming(
                [sys.executable, "-c", script], on_line=_boom
            )

        # Killed, not waited out: the call returned long before the child's sleep ended.
        assert time.monotonic() - started < 30

    def test_a_cancel_ends_a_child_that_prints_nothing(self):
        script = "import time\ntime.sleep(60)\n"
        started = time.monotonic()

        code, _ = SubprocessRunner().run_streaming(
            [sys.executable, "-c", script], cancelled=lambda: True
        )

        assert code != 0
        assert time.monotonic() - started < 30

    def test_a_cancel_check_that_never_fires_lets_the_child_finish(self):
        code, output = SubprocessRunner().run_streaming(
            [sys.executable, "-c", "print('done')"], cancelled=lambda: False
        )

        assert code == 0
        assert b"done" in output

    def test_popen_with_a_log_writes_the_output_there(self, tmp_path):
        log = tmp_path / "server.log"

        proc = SubprocessRunner().popen(
            [
                sys.executable,
                "-c",
                "import sys; print('hello'); sys.stderr.write('oops')",
            ],
            log=log,
        )
        proc.wait(timeout=30)
        if proc.stdin is not None:
            proc.stdin.close()

        text = log.read_text()
        assert "hello" in text
        assert "oops" in text
