"""The model-free install pipeline, over a fake manager and a fake command line."""

from __future__ import annotations

import pytest

from omnia.core.runtime.omnia_infer.tools.cli import InitReport, InstallCancelledError
from omnia.core.runtime.omnia_infer.tools.installer import (
    STEP_LABELS,
    InstallProgress,
    OmniaInferInstaller,
)


class _Manager:
    def __init__(self) -> None:
        self.installs: list[object] = []

    def ensure_installed(self, spec, on_progress=None, *, cancelled=None):
        self.installs.append(cancelled)
        if on_progress is not None:
            on_progress("creating runtime environment")


class _Cli:
    """Records every command; it has no fetch command to call, on purpose."""

    def __init__(self) -> None:
        self.calls: list[tuple] = []

    def init(self, *, port, mode=None, text=None, cancelled=None):
        self.calls.append(("init", mode, text, port))
        return InitReport(mode or "cpu", "cpu", port)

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
    def test_setup_then_init_in_cpu_mode_with_no_model_then_the_key(self):
        cli = _Cli()

        report, _, _ = _install(cli)

        assert cli.calls == [
            ("init", "cpu", None, 8771),
            ("revoke",),
            ("adopt", "k" * 43),
        ]
        assert (report.mode, report.text) == ("cpu", "")

    def test_nothing_is_fetched(self):
        cli = _Cli()

        _install(cli)

        assert not any(call[0] in ("engine", "model", "fetch") for call in cli.calls)
        assert not hasattr(cli, "fetch_model")

    def test_progress_names_each_step(self):
        _, progress, _ = _install(_Cli())

        steps = [p.step for p in progress]
        assert steps.index("setup") < steps.index("token")
        assert set(steps) <= set(STEP_LABELS)

    def test_the_cancel_check_reaches_the_python_download(self):
        _, _, manager = _install(_Cli())

        assert manager.installs and manager.installs[0] is not None

    def test_a_cancel_after_pip_stops_before_any_command(self):
        cli = _Cli()

        with pytest.raises(InstallCancelledError):
            _install(cli, cancelled=lambda: True)

        assert cli.calls == []


class TestCancelToTheEnd:
    def test_a_cancel_during_the_key_step_still_stops_the_install(self):
        cli = _Cli()
        pressed = {"now": False}

        def adopt(token):
            cli.calls.append(("adopt", token))
            pressed["now"] = True  # the learner clicks Cancel while the key is set up

        cli.adopt_token = adopt  # type: ignore[method-assign]

        with pytest.raises(InstallCancelledError):
            _install(cli, cancelled=lambda: pressed["now"])


class TestReinit:
    def test_it_keeps_the_mode_and_models_and_only_names_the_port(self):
        cli = _Cli()

        OmniaInferInstaller(_Manager(), cli).reinit(port=9000)  # type: ignore[arg-type]

        assert cli.calls == [("init", None, None, 9000)]


class TestToken:
    def test_replacing_revokes_then_adopts(self):
        cli = _Cli()

        OmniaInferInstaller(_Manager(), cli).replace_token("n" * 43)  # type: ignore[arg-type]

        assert cli.calls == [("revoke",), ("adopt", "n" * 43)]
