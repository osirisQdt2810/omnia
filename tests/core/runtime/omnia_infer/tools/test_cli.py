"""omnia-infer's command line through the runtime manager (fake runner: no process runs)."""

from __future__ import annotations

import json

import pytest

from omnia.core.providers.errors import ProviderError
from omnia.core.runtime.native_runtime import NativeRuntimeManager
from omnia.core.runtime.omnia_infer.spec import SPEC
from omnia.core.runtime.omnia_infer.tools.cli import (
    Download,
    InstallCancelledError,
    OmniaInferCli,
)
from tests.core.runtime.test_native_runtime import _FakeProcessRunner, _mark_installed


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

    def test_capabilities_without_a_report_is_an_error(self, setup):
        cli, runner, _ = setup
        runner.streaming_output = b"nothing useful\n"

        with pytest.raises(ProviderError, match="no capability report"):
            cli.capabilities()

    def test_init_passes_mode_model_port_and_reads_the_ready_line(self, setup):
        cli, runner, _ = setup
        runner.streaming_output = (
            json.dumps(
                {
                    "event": "ready",
                    "mode": "cpu",
                    "backend": "metal",
                    "model": "m",
                    "port": 8771,
                    "engine_port": 50123,
                }
            )
            + "\n"
        ).encode()

        report = cli.init(mode="cpu", model="m", port=8771)

        assert _tail(runner.streaming_calls[0])[:7] == [
            "init",
            "--mode",
            "cpu",
            "--model",
            "m",
            "--port",
            "8771",
        ]
        assert (report.backend, report.port, report.engine_port) == (
            "metal",
            8771,
            50123,
        )

    def test_the_token_goes_on_stdin_only(self, setup):
        cli, runner, _ = setup
        token = "s3cret-" * 6

        cli.adopt_token(token)

        argv = runner.streaming_calls[0]
        assert _tail(argv)[:4] == ["token", "adopt", "omnia", "--stdin"]
        assert runner.streaming_inputs == [token.encode()]
        assert all(token not in arg for arg in argv)

    def test_a_revoke_of_no_token_is_not_an_error(self, setup):
        cli, runner, _ = setup
        runner.streaming_code = 1

        assert cli.revoke_token() is False


class TestProgress:
    def test_download_lines_become_progress(self, setup):
        cli, runner, _ = setup
        runner.streaming_output = (
            b'{"event": "download", "name": "model.gguf", "done": 500, "total": 1000}\n'
            b"not json\n"
            b'{"event": "ready", "path": "/x"}\n'
        )
        seen: list[Download] = []

        cli.fetch_model("m", progress=seen.append)

        assert seen == [Download("model.gguf", 500, 1000)]
        assert seen[0].percent == 50

    def test_an_unknown_size_is_zero_percent(self):
        assert Download("x", 10, 0).percent == 0

    def test_engines_fetch_names_the_backend(self, setup):
        cli, runner, _ = setup

        cli.fetch_engine("metal", progress=lambda _d: None)

        assert _tail(runner.streaming_calls[0])[:5] == [
            "engines",
            "fetch",
            "llamacpp",
            "--backend",
            "metal",
        ]


class TestFailures:
    def test_the_json_error_line_is_the_reason(self, setup):
        cli, runner, _ = setup
        runner.streaming_code = 1
        runner.streaming_output = (
            b'{"event": "error", "message": "size mismatch for model.gguf"}\n'
            b"omnia-infer: size mismatch for model.gguf\n"
        )

        with pytest.raises(ProviderError, match=r"size mismatch for model\.gguf"):
            cli.fetch_model("m", progress=lambda _d: None)

    def test_the_refusal_line_is_the_reason(self, setup):
        cli, runner, _ = setup
        runner.streaming_code = 1
        runner.streaming_output = (
            b"Traceback noise\nomnia-infer: gpu mode cannot run here: no GPU [no_gpu]\n"
        )

        with pytest.raises(ProviderError, match=r"gpu mode cannot run here"):
            cli.init(mode="gpu", model="m", port=1)

    def test_a_cancel_is_its_own_error(self, setup):
        cli, runner, _ = setup
        runner.streaming_code = -9

        with pytest.raises(InstallCancelledError):
            cli.fetch_model("m", progress=lambda _d: None, cancelled=lambda: True)

        assert runner.streaming_cancels[0] is not None
