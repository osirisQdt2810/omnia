"""The install and switch pipelines, over a fake manager and a fake command line."""

from __future__ import annotations

import pytest

from omnia.core.i18n import tr
from omnia.core.providers.errors import ProviderError
from omnia.core.runtime.omnia_infer.capabilities import ServerCapabilities
from omnia.core.runtime.omnia_infer.tools.cli import (
    Download,
    InitReport,
    InstallCancelledError,
)
from omnia.core.runtime.omnia_infer.tools.installer import (
    InstallProgress,
    OmniaInferInstaller,
)

_CPU_ONLY = {
    "modes": {
        "cpu": {"supported": True, "backend": "cpu", "engine_ready": False},
        "gpu": {"supported": False, "reason_code": "no_gpu", "reason": "no GPU"},
    },
    "recommended_models": {
        "cpu": [
            {"id": "small", "recommended": True},
            {"id": "big"},
        ],
        "gpu": [],
    },
}
_WITH_GPU = {
    "modes": {
        "cpu": {"supported": True, "backend": "cpu", "engine_ready": True},
        "gpu": {"supported": True, "backend": "metal", "engine_ready": False},
    },
    "recommended_models": {
        "cpu": [{"id": "small", "recommended": True}],
        "gpu": [{"id": "big", "recommended": True}, {"id": "small"}],
    },
    "models_present": ["small"],
}


class _Manager:
    def __init__(self) -> None:
        self.installs: list[object] = []

    def ensure_installed(self, spec, on_progress=None, *, cancelled=None):
        self.installs.append(cancelled)
        if on_progress is not None:
            on_progress("creating runtime environment")


class _Cli:
    def __init__(self, report: dict) -> None:
        self.report = report
        self.calls: list[tuple] = []

    def capabilities(self, *, cancelled=None):
        self.calls.append(("capabilities",))
        return ServerCapabilities.parse(self.report)

    def init(self, *, mode, model, port, cancelled=None):
        self.calls.append(("init", mode, model, port))
        return InitReport(mode, "cpu", model, port, 50000)

    def fetch_engine(self, backend, *, progress, cancelled=None):
        self.calls.append(("engine", backend))
        progress(Download("llama.zip", 10_000_000, 20_000_000))

    def fetch_model(self, model, *, progress, cancelled=None):
        self.calls.append(("model", model))
        progress(Download("model.gguf", 1_100_000_000, 1_100_000_000))

    def revoke_token(self):
        self.calls.append(("revoke",))
        return False

    def adopt_token(self, token):
        self.calls.append(("adopt", token))


def _install(cli: _Cli, cancelled=lambda: False):
    progress: list[InstallProgress] = []
    manager = _Manager()
    report = OmniaInferInstaller(manager, cli).install(  # type: ignore[arg-type]
        token="k" * 43, port=8771, feedback=progress.append, cancelled=cancelled
    )
    return report, progress, manager


class TestInstall:
    def test_runs_the_steps_in_order_in_cpu_mode_with_the_recommended_model(self):
        cli = _Cli(_CPU_ONLY)

        report, _, _ = _install(cli)

        assert cli.calls == [
            ("capabilities",),
            ("init", "cpu", "small", 8771),
            ("engine", "cpu"),
            ("model", "small"),
            ("revoke",),
            ("adopt", "k" * 43),
        ]
        assert report.model == "small"

    def test_progress_names_each_step(self):
        _, progress, _ = _install(_Cli(_CPU_ONLY))

        steps = [p.step for p in progress]
        assert steps.index("setup") < steps.index("capabilities")
        assert steps.index("engine") < steps.index("model") < steps.index("token")
        model = [p for p in progress if p.step == "model" and p.percent == 100]
        assert "1100 of 1100 MB" in tr(model[0].detail)

    def test_the_cancel_check_reaches_the_python_download(self):
        _, _, manager = _install(_Cli(_CPU_ONLY))

        assert manager.installs and manager.installs[0] is not None

    def test_a_cancel_after_pip_stops_before_any_command(self):
        cli = _Cli(_CPU_ONLY)

        with pytest.raises(InstallCancelledError):
            _install(cli, cancelled=lambda: True)

        assert cli.calls == []

    def test_a_machine_that_cannot_run_cpu_mode_is_refused_with_the_reason(self):
        report = {
            "modes": {
                "cpu": {"supported": False, "reason_code": "no_build", "reason": "x"}
            }
        }
        cli = _Cli(report)

        with pytest.raises(ProviderError, match="cannot run on this computer"):
            _install(cli)

        assert [c[0] for c in cli.calls] == ["capabilities"]


class TestSwitch:
    def _switch(self, report, mode, model=""):
        cli = _Cli(report)
        progress: list[InstallProgress] = []
        result = OmniaInferInstaller(_Manager(), cli).switch(  # type: ignore[arg-type]
            mode=mode, model=model, port=8771, feedback=progress.append
        )
        return result, cli

    def test_downloads_only_what_is_missing_then_inits(self):
        result, cli = self._switch(_WITH_GPU, "gpu")

        assert cli.calls == [
            ("capabilities",),
            ("engine", "metal"),
            ("model", "big"),
            ("init", "gpu", "big", 8771),
        ]
        assert result.model == "big"

    def test_a_present_model_and_a_ready_engine_are_not_fetched(self):
        _, cli = self._switch(_WITH_GPU, "cpu", "small")

        assert cli.calls == [("capabilities",), ("init", "cpu", "small", 8771)]

    def test_an_unsupported_gpu_is_refused_before_any_download(self):
        with pytest.raises(ProviderError, match="not supported on this computer"):
            self._switch(_CPU_ONLY, "gpu")

    def test_a_model_not_offered_for_the_mode_is_refused(self):
        with pytest.raises(ProviderError, match="no model “nope”"):
            self._switch(_WITH_GPU, "gpu", "nope")


class TestToken:
    def test_replacing_revokes_then_adopts(self):
        cli = _Cli(_CPU_ONLY)

        OmniaInferInstaller(_Manager(), cli).replace_token("n" * 43)  # type: ignore[arg-type]

        assert cli.calls == [("revoke",), ("adopt", "n" * 43)]
