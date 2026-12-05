"""omnia-infer's command line through the runtime manager (fake runner: no process runs)."""

from __future__ import annotations

import json

import pytest

from omnia.core.providers.errors import ProviderError
from omnia.core.runtime.native_runtime import NativeRuntimeManager
from omnia.core.runtime.omnia_infer.spec import SPEC
from omnia.core.runtime.omnia_infer.tools.cli import (
    InstallCancelledError,
    OmniaInferCli,
)
from tests.core.runtime.native_runtime.test_manager import (
    _FakeProcessRunner,
    _mark_installed,
)


@pytest.fixture
def setup(tmp_path):
    runner = _FakeProcessRunner()
    manager = NativeRuntimeManager(tmp_path, runner)
    _mark_installed(manager, SPEC)
    return OmniaInferCli(manager), runner, manager


def _tail(argv: list[str]) -> list[str]:
    """The command after ``{python} -m omnia_infer``."""
    return argv[3:]


class TestCommands:
    def test_every_command_runs_the_module_with_the_home(self, setup):
        cli, runner, manager = setup

        cli.revoke_token()

        argv = runner.streaming_calls[0]
        assert argv[:3] == [str(manager.venv_python(SPEC)), "-m", "omnia_infer"]
        assert argv[-2:] == ["--home", str(manager.home_dir(SPEC))]

    def test_capabilities_reads_the_indented_report(self, setup):
        cli, runner, _ = setup
        report = {"version": "0.3.0", "modes": {"cpu": {"supported": True}}}
        runner.streaming_output = json.dumps(report, indent=2).encode()

        caps = cli.capabilities()

        assert caps.version == "0.3.0" and caps.mode("cpu").supported
        assert _tail(runner.streaming_calls[0])[:2] == ["capabilities", "--json"]

    def test_capabilities_skips_an_event_printed_before_the_report(self, setup):
        cli, runner, _ = setup
        report = {"version": "0.4.1", "modes": {"cpu": {"supported": True}}}
        runner.streaming_output = (
            b'{"event": "warning", "code": "glibc_too_old", "message": "x"}\n'
            + json.dumps(report, indent=2).encode()
        )

        caps = cli.capabilities()

        assert caps.version == "0.4.1" and caps.mode("cpu").supported

    def test_capabilities_without_a_report_is_an_error(self, setup):
        cli, runner, _ = setup
        runner.streaming_output = b"nothing useful\n"

        with pytest.raises(ProviderError, match="no capability report"):
            cli.capabilities()

    def test_init_passes_mode_text_port_and_reads_the_ready_line(self, setup):
        cli, runner, _ = setup
        runner.streaming_output = (
            json.dumps(
                {
                    "event": "ready",
                    "mode": "cpu",
                    "backend": "metal",
                    "text": "m",
                    "stt": ["whisper-small.en"],
                    "port": 8771,
                }
            )
            + "\n"
        ).encode()

        report = cli.init(mode="cpu", text="m", port=8771)

        assert _tail(runner.streaming_calls[0])[:7] == [
            "init",
            "--mode",
            "cpu",
            "--text",
            "m",
            "--port",
            "8771",
        ]
        assert (report.backend, report.port, report.text, report.stt) == (
            "metal",
            8771,
            "m",
            ("whisper-small.en",),
        )

    def test_init_with_only_a_port_keeps_the_rest_of_the_home(self, setup):
        cli, runner, _ = setup

        cli.init(port=9000)

        assert _tail(runner.streaming_calls[0])[:3] == ["init", "--port", "9000"]

    def test_init_with_no_model_says_so_explicitly(self, setup):
        cli, runner, _ = setup

        cli.init(mode="cpu", text="", port=9000)

        assert _tail(runner.streaming_calls[0])[:5] == [
            "init",
            "--mode",
            "cpu",
            "--text",
            "",
        ]

    def test_the_token_goes_on_stdin_only(self, setup):
        cli, runner, _ = setup
        token = "s3cret-" * 6

        cli.adopt_token(token)

        argv = runner.streaming_calls[0]
        assert _tail(argv)[:5] == ["token", "adopt", "omnia", "--stdin", "--admin"]
        assert runner.streaming_inputs == [token.encode()]
        assert all(token not in arg for arg in argv)

    def test_a_revoke_of_no_token_is_not_an_error(self, setup):
        cli, runner, _ = setup
        runner.streaming_code = 1

        assert cli.revoke_token() is False


class TestFailures:
    def test_the_json_error_line_is_the_reason(self, setup):
        cli, runner, _ = setup
        runner.streaming_code = 1
        runner.streaming_output = (
            b'{"event": "error", "code": "config", "message": "bad home config"}\n'
            b"omnia-infer: bad home config\n"
        )

        with pytest.raises(ProviderError, match=r"bad home config") as caught:
            cli.init(port=1)

        assert "exit code" not in str(caught.value)

    def test_the_reason_is_logged_not_only_the_exit_code(self, setup, caplog):
        cli, runner, _ = setup
        runner.streaming_code = 1
        runner.streaming_output = b'{"event": "error", "code": "token", "message": "token adopt: too short"}\n'

        with caplog.at_level("WARNING", logger="omnia"), pytest.raises(ProviderError):
            cli.adopt_token("x" * 30)

        logged = " ".join(record.getMessage() for record in caplog.records)
        assert "token adopt: too short" in logged and "[token]" in logged
        assert "x" * 30 not in logged

    def test_omnia_llms_refusal_prefix_is_read_too(self, setup):
        cli, runner, _ = setup
        runner.streaming_code = 1
        runner.streaming_output = b"omnia-llm: an old home's reason\n"

        with pytest.raises(ProviderError, match="an old home's reason"):
            cli.init(port=1)

    def test_the_refusal_line_is_the_reason(self, setup):
        cli, runner, _ = setup
        runner.streaming_code = 1
        runner.streaming_output = (
            b"Traceback noise\nomnia-infer: gpu mode cannot run here: no GPU [no_gpu]\n"
        )

        with pytest.raises(ProviderError, match=r"gpu mode cannot run here"):
            cli.init(mode="gpu", text="m", port=1)

    def test_a_cancel_is_its_own_error(self, setup):
        cli, runner, _ = setup
        runner.streaming_code = -9

        with pytest.raises(InstallCancelledError):
            cli.init(port=1, cancelled=lambda: True)

        assert runner.streaming_cancels[0] is not None
