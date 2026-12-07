"""Tests for the NativeRuntimeManager sidecar-venv seam (ADR-005, Phase A).

Fully offline: a ``_FakeProcessRunner`` records and scripts ``run``/``popen``/``which``/
``is_listening`` so no real subprocess, venv, pip, or socket is touched. The Windows path
layout is exercised by monkeypatching the module-level ``_IS_WINDOWS`` seam, so both the
POSIX (``bin/python``) and Windows (``Scripts/python.exe``) branches are covered on one host.
"""

from __future__ import annotations

import subprocess
import sys
import time
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import pytest

from omnia.core.providers.errors import ProviderError
from omnia.core.system.native_runtimes import venvs as native_runtime
from omnia.core.system.native_runtimes.venvs import (
    BootstrapInterpreter,
    NativeRuntimeManager,
    NativeRuntimeSpec,
    available_native_runtimes,
)
from omnia.core.system.native_runtimes.venvs import (
    native_runtime as lookup_native_runtime,
)
from omnia.core.system.native_runtimes.venvs import (
    native_runtimes_by_section,
    register_native_runtime,
)
from omnia.core.system.native_runtimes.venvs.files import InstallMarker


class _FakeProc:
    """Minimal process handle: scriptable ``poll`` sequence + recorded lifecycle calls."""

    def __init__(self, poll_results: Sequence[int | None] | None = None) -> None:
        # Each poll() pops the next result; None = still running. Default: always running.
        self._poll_results = list(poll_results or [])
        self.terminated = False
        self.killed = False
        self.waited = False

    def poll(self) -> int | None:
        if self._poll_results:
            return self._poll_results.pop(0)
        return None

    def terminate(self) -> None:
        self.terminated = True

    def wait(self, timeout: float | None = None) -> int:
        self.waited = True
        return 0

    def kill(self) -> None:
        self.killed = True


class _FakeProcessRunner:
    """Records calls and returns scripted values; no real OS interaction."""

    def __init__(
        self,
        *,
        which_map: dict[str, str] | None = None,
        run_codes: Sequence[int] | None = None,
        listening: Sequence[bool] | None = None,
        proc: _FakeProc | None = None,
        free_port: int | None = None,
        python_versions: dict[str, tuple[int, int] | None] | None = None,
    ) -> None:
        self._which_map = which_map or {}
        self._run_codes = list(run_codes or [])
        self._listening = list(listening or [])
        self._proc = proc or _FakeProc()
        self._free_port = free_port
        self._python_versions = python_versions or {}
        self.run_calls: list[list[str]] = []
        self.run_inputs: list[bytes | None] = []
        self.popen_calls: list[list[str]] = []
        self.which_calls: list[str] = []
        self.python_version_calls: list[str] = []
        self.is_listening_calls: list[tuple[str, int]] = []
        self.terminated: list[Any] = []
        self.capture_stdout: bytes = b""
        self.popen_logs: list[Path | None] = []
        self.streaming_calls: list[list[str]] = []
        self.streaming_inputs: list[bytes | None] = []
        self.streaming_cancels: list[Any] = []
        self.streaming_output: bytes = b""
        self.streaming_code: int = 0

    def which(self, exe: str) -> str | None:
        self.which_calls.append(exe)
        return self._which_map.get(exe)

    def python_version(self, exe: str) -> tuple[int, int] | None:
        self.python_version_calls.append(exe)
        return self._python_versions.get(exe)

    def run(
        self,
        argv: Sequence[str],
        *,
        input: bytes | None = None,
        timeout: float | None = None,
    ) -> int:
        self.run_calls.append(list(argv))
        self.run_inputs.append(input)
        code = self._run_codes.pop(0) if self._run_codes else 0
        # Mimic `python -m venv <dir>` materializing the venv interpreter on success, so
        # is_installed (which checks the python exists) reflects a real install.
        if code == 0 and len(argv) >= 3 and argv[1] == "-m" and argv[2] == "venv":
            venv_python = Path(argv[-1]) / (
                "Scripts/python.exe"
                if native_runtime.manager._IS_WINDOWS
                else "bin/python"
            )
            venv_python.parent.mkdir(parents=True, exist_ok=True)
            venv_python.write_text("#!python", encoding="utf-8")
        return code

    def run_capture(
        self,
        argv: Sequence[str],
        *,
        input: bytes | None = None,
        timeout: float | None = None,
        merge_stderr: bool = False,
    ) -> tuple[int, bytes]:
        code = self.run(argv, input=input, timeout=timeout)
        return code, self.capture_stdout

    def popen(self, argv: Sequence[str], *, log: Path | None = None) -> _FakeProc:
        self.popen_calls.append(list(argv))
        self.popen_logs.append(log)
        return self._proc

    def run_streaming(
        self,
        argv: Sequence[str],
        *,
        input: bytes | None = None,
        on_line: Any = None,
        cancelled: Any = None,
    ) -> tuple[int, bytes]:
        self.streaming_calls.append(list(argv))
        self.streaming_inputs.append(input)
        self.streaming_cancels.append(cancelled)
        if on_line is not None:
            for line in self.streaming_output.decode().splitlines():
                on_line(line)
        return self.streaming_code, self.streaming_output

    def is_listening(self, host: str, port: int, timeout: float = 1.0) -> bool:
        self.is_listening_calls.append((host, port))
        return self._listening.pop(0) if self._listening else False

    def free_port(self) -> int:
        assert self._free_port is not None, "test did not script a free_port"
        return self._free_port

    def terminate(self, proc: Any) -> None:
        self.terminated.append(proc)


def _server_spec(**overrides: Any) -> NativeRuntimeSpec:
    kwargs: dict[str, Any] = {
        "name": "viettts",
        "section": "tts",
        "label": "VietTTS (Vietnamese, local)",
        "size_hint": "~2 GB",
        "pip_packages": ("viet-tts",),
        "mode": "server",
        "server_argv": (
            "{python}",
            "-m",
            "viettts",
            "--host",
            "{host}",
            "--port",
            "{port}",
        ),
        "port": 8298,
    }
    kwargs.update(overrides)
    return NativeRuntimeSpec(**kwargs)


def _cli_spec(**overrides: Any) -> NativeRuntimeSpec:
    kwargs: dict[str, Any] = {
        "name": "piper",
        "section": "tts",
        "label": "Piper (offline neural, local)",
        "size_hint": "~50 MB",
        "pip_packages": ("piper-tts", "onnxruntime"),
        "mode": "cli",
        "cli_argv": ("{python}", "-m", "piper"),
    }
    kwargs.update(overrides)
    return NativeRuntimeSpec(**kwargs)


def _mark_installed(manager: NativeRuntimeManager, spec: NativeRuntimeSpec) -> None:
    """Simulate a completed install: create the venv python + the marker file on disk."""
    venv_python = manager.venv_python(spec)
    venv_python.parent.mkdir(parents=True, exist_ok=True)
    venv_python.write_text("#!python", encoding="utf-8")
    InstallMarker(manager.venv_dir(spec)).write(spec.pip_packages)


class TestNativeRuntimeSpec:
    def test_valid_server_spec(self) -> None:
        spec = _server_spec()
        assert spec.mode == "server"
        assert spec.server_argv[0] == "{python}"

    def test_valid_cli_spec(self) -> None:
        spec = _cli_spec()
        assert spec.mode == "cli"
        assert spec.cli_argv[0] == "{python}"

    def test_unknown_mode_raises(self) -> None:
        with pytest.raises(ValueError, match="mode must be"):
            NativeRuntimeSpec(
                name="x", pip_packages=("p",), mode="daemon", section="tts", label="X"
            )

    def test_empty_section_raises(self) -> None:
        with pytest.raises(ValueError, match="section must be"):
            NativeRuntimeSpec(
                name="x",
                pip_packages=("p",),
                mode="cli",
                cli_argv=("{python}",),
                label="X",
            )

    def test_empty_label_raises(self) -> None:
        with pytest.raises(ValueError, match="label must be"):
            NativeRuntimeSpec(
                name="x",
                pip_packages=("p",),
                mode="cli",
                cli_argv=("{python}",),
                section="tts",
            )

    def test_size_hint_is_carried(self) -> None:
        assert _server_spec().size_hint == "~2 GB"

    def test_server_mode_without_argv_raises(self) -> None:
        with pytest.raises(ValueError, match="requires server_argv"):
            NativeRuntimeSpec(
                name="x", pip_packages=("p",), mode="server", section="tts", label="X"
            )

    def test_cli_mode_without_argv_raises(self) -> None:
        with pytest.raises(ValueError, match="requires cli_argv"):
            NativeRuntimeSpec(
                name="x", pip_packages=("p",), mode="cli", section="tts", label="X"
            )

    def test_min_python_defaults_to_3_9(self) -> None:
        assert _server_spec().min_python == (3, 9)

    def test_min_python_is_carried(self) -> None:
        assert _server_spec(min_python=(3, 10)).min_python == (3, 10)

    def test_min_python_wrong_length_raises(self) -> None:
        with pytest.raises(ValueError, match="min_python must be"):
            _server_spec(min_python=(3,))

    def test_min_python_non_int_raises(self) -> None:
        with pytest.raises(ValueError, match="min_python must be"):
            _server_spec(min_python=(3, "10"))

    def test_max_python_defaults_to_no_ceiling(self) -> None:
        assert _server_spec().max_python is None

    def test_max_python_is_carried(self) -> None:
        spec = _server_spec(min_python=(3, 10), max_python=(3, 13))
        assert spec.max_python == (3, 13)

    @pytest.mark.parametrize("bad", [(3,), (3, "13"), (3, 10), (3, 9)])
    def test_max_python_must_be_a_pair_above_the_floor(self, bad: Any) -> None:
        with pytest.raises(ValueError, match="max_python must be"):
            _server_spec(min_python=(3, 10), max_python=bad)


class TestHostPython:
    @pytest.fixture(autouse=True)
    def _no_fs_globs(self, monkeypatch: pytest.MonkeyPatch) -> None:
        # Keep discovery hermetic: no real filesystem globbing. Candidates are driven purely
        # through the fake runner's ``which`` + ``python_version``.
        monkeypatch.setattr(native_runtime.interpreter, "_PYTHON_SEARCH_GLOBS", ())
        monkeypatch.setattr(
            native_runtime.interpreter, "_WINDOWS_PYTHON_SEARCH_GLOBS", ()
        )

    def test_explicit_override_wins(self, tmp_path: Path) -> None:
        runner = _FakeProcessRunner(which_map={"python3": "/usr/bin/python3"})
        manager = NativeRuntimeManager(
            tmp_path, runner, host_python="/opt/py/bin/python"
        )
        # No version check on an explicit override (an explicit/test choice).
        assert manager.host_python() == "/opt/py/bin/python"
        assert runner.which_calls == []  # override short-circuits PATH probing
        assert runner.python_version_calls == []

    def test_falls_back_to_python3(self, tmp_path: Path) -> None:
        runner = _FakeProcessRunner(
            which_map={"python3": "/usr/bin/python3"},
            python_versions={"/usr/bin/python3": (3, 12)},
        )
        manager = NativeRuntimeManager(tmp_path, runner)
        assert manager.host_python() == "/usr/bin/python3"

    def test_prefers_versioned_minor_over_generic_python3(self, tmp_path: Path) -> None:
        # Both report the same (established) minor, so they tie on rank; the versioned
        # which-name (discovered first) breaks the tie over the generic python3.
        runner = _FakeProcessRunner(
            which_map={
                "python3.12": "/usr/bin/python3.12",
                "python3": "/usr/bin/python3",
            },
            python_versions={
                "/usr/bin/python3.12": (3, 12),
                "/usr/bin/python3": (3, 12),
            },
        )
        manager = NativeRuntimeManager(tmp_path, runner)
        assert manager.host_python() == "/usr/bin/python3.12"

    def test_falls_back_to_python_when_no_python3(self, tmp_path: Path) -> None:
        runner = _FakeProcessRunner(
            which_map={"python": "/usr/bin/python"},
            python_versions={"/usr/bin/python": (3, 11)},
        )
        manager = NativeRuntimeManager(tmp_path, runner)
        assert manager.host_python() == "/usr/bin/python"

    def test_probes_py_launcher_on_windows(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setattr(native_runtime.interpreter, "_IS_WINDOWS", True)
        runner = _FakeProcessRunner(
            which_map={"py": r"C:\Windows\py.exe"},
            python_versions={r"C:\Windows\py.exe": (3, 12)},
        )
        manager = NativeRuntimeManager(tmp_path, runner)
        assert manager.host_python() == r"C:\Windows\py.exe"
        assert "py" in runner.which_calls

    def test_skips_too_old_picks_satisfying_for_min_python(
        self, tmp_path: Path
    ) -> None:
        # A 3.9 interpreter is skipped for a (3, 10) floor; the next, newer candidate is chosen.
        runner = _FakeProcessRunner(
            which_map={
                "python3": "/usr/bin/python3",
                "python3.11": "/opt/py/bin/python3.11",
            },
            python_versions={
                "/usr/bin/python3": (3, 9),
                "/opt/py/bin/python3.11": (3, 11),
            },
        )
        manager = NativeRuntimeManager(tmp_path, runner)
        assert manager.host_python((3, 10)) == "/opt/py/bin/python3.11"

    def test_prefers_established_minor_over_bleeding_edge(self, tmp_path: Path) -> None:
        # Both clear the (3, 10) floor, but 3.14 is too new for native wheels (torch/onnxruntime
        # lag CPython), so the established 3.13 must win — even though the 3.14 interpreter is
        # DISCOVERED FIRST (it answers to an earlier which-name). Rank, not discovery order,
        # decides. Driven purely through the fake which + python_version (no real FS / globs).
        # The which-names are probed in _PREFERRED_HOST_PYTHONS order, so the bleeding-edge
        # interpreter (reached via the earlier-probed "python3" generic) is discovered before the
        # established 3.13 — yet 3.13 still wins on rank. Versions come from the probe, not the
        # filename, which is exactly why an interpreter's real version is what's ranked.
        runner = _FakeProcessRunner(
            which_map={
                "python3": "/usr/bin/python3",  # generic; here it is a 3.14
                "python": "/usr/bin/python3.13",  # an established 3.13, discovered later
            },
            python_versions={
                "/usr/bin/python3": (
                    3,
                    14,
                ),  # not in _PREFERRED_HOST_PYTHONS (last resort)
                "/usr/bin/python3.13": (3, 13),  # established (rank 0)
            },
        )
        manager = NativeRuntimeManager(tmp_path, runner)
        assert manager.host_python((3, 10)) == "/usr/bin/python3.13"

    def test_a_ceiling_skips_the_best_ranked_too_new_python(
        self, tmp_path: Path
    ) -> None:
        # 3.13 outranks 3.11, but a runtime capped below 3.13 (kokoro) cannot install into it.
        runner = _FakeProcessRunner(
            which_map={
                "python3.13": "/usr/bin/python3.13",
                "python3.11": "/opt/py/bin/python3.11",
            },
            python_versions={
                "/usr/bin/python3.13": (3, 13),
                "/opt/py/bin/python3.11": (3, 11),
            },
        )
        manager = NativeRuntimeManager(tmp_path, runner)
        assert manager.host_python((3, 10)) == "/usr/bin/python3.13"
        assert manager.host_python((3, 10), (3, 13)) == "/opt/py/bin/python3.11"

    def test_windows_ceiling_finds_the_installer_folder_python(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        # `py` answers with the newest (3.13); the 3.12 is only reachable through the folder
        # the python.org installer uses, which is what a < 3.13 runtime (kokoro) needs.
        monkeypatch.setattr(native_runtime.interpreter, "_IS_WINDOWS", True)
        monkeypatch.setattr(
            native_runtime.interpreter,
            "_WINDOWS_PYTHON_SEARCH_GLOBS",
            (("LOCALAPPDATA", "Programs/Python/Python3*/python.exe"),),
        )
        local = tmp_path / "AppData" / "Local"
        py312 = local / "Programs" / "Python" / "Python312" / "python.exe"
        py312.parent.mkdir(parents=True)
        py312.write_text("", encoding="utf-8")
        monkeypatch.setenv("LOCALAPPDATA", str(local))
        runner = _FakeProcessRunner(
            which_map={"py": r"C:\Windows\py.exe"},
            python_versions={r"C:\Windows\py.exe": (3, 13), str(py312): (3, 12)},
        )
        manager = NativeRuntimeManager(tmp_path / "envs", runner)

        assert manager.host_python((3, 10), (3, 13)) == str(py312)
        assert manager.host_python((3, 10)) == r"C:\Windows\py.exe"

    def test_windows_globs_skip_an_unset_variable(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setattr(native_runtime.interpreter, "_IS_WINDOWS", True)
        monkeypatch.setattr(
            native_runtime.interpreter,
            "_WINDOWS_PYTHON_SEARCH_GLOBS",
            (("OMNIA_TEST_UNSET_DIR", "Python3*/python.exe"),),
        )
        monkeypatch.delenv("OMNIA_TEST_UNSET_DIR", raising=False)

        assert BootstrapInterpreter._glob_python_candidates() == []

    def test_returns_none_when_only_too_old_python(self, tmp_path: Path) -> None:
        runner = _FakeProcessRunner(
            which_map={"python3": "/usr/bin/python3"},
            python_versions={"/usr/bin/python3": (3, 9)},
        )
        manager = NativeRuntimeManager(tmp_path, runner)
        assert manager.host_python((3, 10)) is None

    def test_returns_none_when_no_python(self, tmp_path: Path) -> None:
        runner = _FakeProcessRunner(which_map={})
        manager = NativeRuntimeManager(tmp_path, runner)
        assert manager.host_python() is None


class TestVenvPython:
    def test_posix_layout(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setattr(native_runtime.manager, "_IS_WINDOWS", False)
        manager = NativeRuntimeManager(tmp_path, _FakeProcessRunner())
        spec = _server_spec()
        assert manager.venv_python(spec) == tmp_path / "viettts" / "bin" / "python"

    def test_windows_layout(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setattr(native_runtime.manager, "_IS_WINDOWS", True)
        manager = NativeRuntimeManager(tmp_path, _FakeProcessRunner())
        spec = _server_spec()
        assert (
            manager.venv_python(spec) == tmp_path / "viettts" / "Scripts" / "python.exe"
        )


class TestEnsureInstalled:
    @pytest.fixture(autouse=True)
    def _no_fs_globs(self, monkeypatch: pytest.MonkeyPatch) -> None:
        # Hermetic: drive host-Python discovery through the fake runner only, no real FS.
        monkeypatch.setattr(native_runtime.interpreter, "_PYTHON_SEARCH_GLOBS", ())
        monkeypatch.setattr(
            native_runtime.interpreter, "_WINDOWS_PYTHON_SEARCH_GLOBS", ()
        )

    def test_idempotent_when_marker_present(self, tmp_path: Path) -> None:
        runner = _FakeProcessRunner(which_map={"python3": "/usr/bin/python3"})
        manager = NativeRuntimeManager(tmp_path, runner)
        spec = _server_spec()
        _mark_installed(manager, spec)

        manager.ensure_installed(spec)

        assert runner.run_calls == []  # nothing run when already installed

    def test_creates_venv_then_pip_installs_in_order(self, tmp_path: Path) -> None:
        runner = _FakeProcessRunner(
            which_map={"python3": "/usr/bin/python3"},
            python_versions={"/usr/bin/python3": (3, 12)},
            run_codes=[0, 0, 0],
        )
        manager = NativeRuntimeManager(tmp_path, runner)
        spec = _server_spec()
        progress: list[str] = []

        manager.ensure_installed(spec, on_progress=progress.append)

        venv_python = str(manager.venv_python(spec))
        assert runner.run_calls[0] == [
            "/usr/bin/python3",
            "-m",
            "venv",
            "--clear",
            str(manager.venv_dir(spec)),
        ]
        # Best-effort pip upgrade, then the package install.
        assert runner.run_calls[1] == [
            venv_python,
            "-m",
            "pip",
            "install",
            "--upgrade",
            "pip",
        ]
        assert runner.run_calls[2] == [
            venv_python,
            "-m",
            "pip",
            "install",
            "viet-tts",
        ]
        assert manager.is_installed(spec)  # marker written on success
        assert progress  # progress reported around the steps

    def test_raises_when_no_host_python(self, tmp_path: Path) -> None:
        runner = _FakeProcessRunner(which_map={})
        manager = NativeRuntimeManager(tmp_path, runner)
        with pytest.raises(ProviderError, match="install Python"):
            manager.ensure_installed(_server_spec())

    def test_raises_when_only_too_old_python_for_min(self, tmp_path: Path) -> None:
        # spec needs >=3.10 but only a 3.9 interpreter exists: a clear error, and NOTHING runs
        # (no venv created, no pip).
        runner = _FakeProcessRunner(
            which_map={"python3": "/usr/bin/python3"},
            python_versions={"/usr/bin/python3": (3, 9)},
        )
        manager = NativeRuntimeManager(tmp_path, runner)
        spec = _server_spec(min_python=(3, 10))
        with pytest.raises(ProviderError, match=r"needs Python >= 3\.10"):
            manager.ensure_installed(spec)
        assert runner.run_calls == []  # no venv, no pip
        assert not manager.venv_dir(spec).exists()

    def test_raises_naming_both_bounds_when_only_too_new_python(
        self, tmp_path: Path
    ) -> None:
        runner = _FakeProcessRunner(
            which_map={"python3": "/usr/bin/python3"},
            python_versions={"/usr/bin/python3": (3, 13)},
        )
        manager = NativeRuntimeManager(tmp_path, runner)
        spec = _server_spec(min_python=(3, 10), max_python=(3, 13))
        with pytest.raises(ProviderError, match=r"needs Python >= 3\.10 and < 3\.13"):
            manager.ensure_installed(spec)
        assert runner.run_calls == []  # no venv, no pip

    def test_raises_when_venv_create_fails(self, tmp_path: Path) -> None:
        runner = _FakeProcessRunner(
            which_map={"python3": "/usr/bin/python3"},
            python_versions={"/usr/bin/python3": (3, 12)},
            run_codes=[1],
        )
        manager = NativeRuntimeManager(tmp_path, runner)
        with pytest.raises(ProviderError, match="venv"):
            manager.ensure_installed(_server_spec())

    def test_raises_when_pip_install_fails(self, tmp_path: Path) -> None:
        # run_codes: venv create (0), pip upgrade (0, best-effort), then the package install (1).
        runner = _FakeProcessRunner(
            which_map={"python3": "/usr/bin/python3"},
            python_versions={"/usr/bin/python3": (3, 12)},
            run_codes=[0, 0, 1],
        )
        # pip's real error (captured via merge_stderr) is surfaced in the message so the user
        # sees WHY — e.g. no matching wheel for their Python.
        runner.capture_stdout = b"ERROR: Could not find a version that satisfies torch"
        manager = NativeRuntimeManager(tmp_path, runner)
        spec = _server_spec()
        with pytest.raises(ProviderError, match="satisfies torch") as exc:
            manager.ensure_installed(spec)
        assert "pip install" in str(exc.value)
        assert not manager.is_installed(spec)  # no marker on failed install


class TestAnOlderInstall:
    """A venv installed with other pins (an older marker says only ``ok``) is updated in
    place: its venv and ``home`` stay."""

    def _older(self, tmp_path: Path) -> tuple[NativeRuntimeManager, Any, Any]:
        runner = _FakeProcessRunner(run_codes=[0])
        manager = NativeRuntimeManager(tmp_path, runner)
        spec = _server_spec()
        _mark_installed(manager, spec)
        InstallMarker(manager.venv_dir(spec)).path.write_text("ok", encoding="utf-8")
        (manager.home_dir(spec) / "models").mkdir(parents=True)
        return manager, runner, spec

    def test_it_is_installed_but_not_current(self, tmp_path: Path) -> None:
        manager, _runner, spec = self._older(tmp_path)

        assert manager.is_installed(spec) and not manager.is_current(spec)

    def test_ensure_installed_upgrades_the_packages_in_place(
        self, tmp_path: Path
    ) -> None:
        manager, runner, spec = self._older(tmp_path)

        manager.ensure_installed(spec)

        venv_python = str(manager.venv_python(spec))
        # --force-reinstall: a same-version re-pin is never "already satisfied".
        assert runner.run_calls == [
            [
                venv_python,
                "-m",
                "pip",
                "install",
                "--upgrade",
                "--force-reinstall",
                "viet-tts",
            ]
        ]
        assert manager.is_current(spec)
        assert (manager.home_dir(spec) / "models").is_dir()  # the weights stay

    def test_a_current_install_is_left_alone(self, tmp_path: Path) -> None:
        manager, runner, spec = self._older(tmp_path)
        manager.ensure_installed(spec)
        runner.run_calls.clear()

        manager.ensure_installed(spec)

        assert runner.run_calls == []


class TestEnsureRunning:
    def test_returns_when_already_listening(self, tmp_path: Path) -> None:
        runner = _FakeProcessRunner(listening=[True])
        manager = NativeRuntimeManager(tmp_path, runner)
        spec = _server_spec()

        host, port = manager.ensure_running(spec)

        assert (host, port) == ("127.0.0.1", 8298)
        assert runner.popen_calls == []  # reuse, no spawn

    def test_popens_then_polls_when_installed(self, tmp_path: Path) -> None:
        proc = _FakeProc()
        runner = _FakeProcessRunner(
            listening=[False, True],  # not up at check, then up after popen
            proc=proc,
        )
        manager = NativeRuntimeManager(tmp_path, runner)
        spec = _server_spec()
        _mark_installed(manager, spec)

        host, port = manager.ensure_running(spec)

        assert (host, port) == ("127.0.0.1", 8298)
        assert runner.run_calls == []  # never auto-installs from the run path
        venv_python = str(manager.venv_python(spec))
        assert runner.popen_calls[0] == [
            venv_python,
            "-m",
            "viettts",
            "--host",
            "127.0.0.1",
            "--port",
            "8298",
        ]

    def test_raises_when_not_installed(self, tmp_path: Path) -> None:
        runner = _FakeProcessRunner(
            which_map={"python3": "/usr/bin/python3"}, listening=[False]
        )
        manager = NativeRuntimeManager(tmp_path, runner)

        with pytest.raises(ProviderError, match="isn't installed"):
            manager.ensure_running(_server_spec())

        assert runner.run_calls == []  # no venv/pip ran
        assert runner.popen_calls == []  # no server spawned

    def test_the_message_names_where_to_install_it(self, tmp_path: Path) -> None:
        # The toggle lives in the Settings window, reached from the AI category — not in
        # any one feature's options, since every AI feature shares the runtimes.
        manager = NativeRuntimeManager(tmp_path, _FakeProcessRunner())

        with pytest.raises(ProviderError) as caught:
            manager.require_installed(_server_spec())

        assert "Tools → Omnia → AI → Settings → Native runtimes" in str(caught.value)

    def test_reuses_tracked_server_without_respawn(self, tmp_path: Path) -> None:
        # A second ensure_running for the same spec must NOT spawn a second sidecar: it reuses
        # the live tracked one (the guard that stops two concurrent callers double-binding a
        # fixed port). listening: call1 = [check False, poll True]; call2 = [check False (still
        # starting → tracked reuse), poll True].
        proc = _FakeProc()  # stays running (poll() → None)
        runner = _FakeProcessRunner(listening=[False, True, False, True], proc=proc)
        manager = NativeRuntimeManager(tmp_path, runner)
        spec = _server_spec()
        _mark_installed(manager, spec)

        manager.ensure_running(spec)
        manager.ensure_running(spec)

        assert len(runner.popen_calls) == 1  # reused, not respawned

    def test_picks_free_port_when_spec_port_zero(self, tmp_path: Path) -> None:
        runner = _FakeProcessRunner(free_port=54321, listening=[True])
        manager = NativeRuntimeManager(tmp_path, runner)
        spec = _server_spec(port=0)

        _host, port = manager.ensure_running(spec)

        assert port == 54321
        assert runner.is_listening_calls[0] == ("127.0.0.1", 54321)

    def test_substitutes_bin_token_in_server_argv(self, tmp_path: Path) -> None:
        proc = _FakeProc()
        runner = _FakeProcessRunner(listening=[False, True], proc=proc)
        manager = NativeRuntimeManager(tmp_path, runner)
        spec = _server_spec(server_argv=("{bin}/viettts", "server", "--port", "{port}"))
        _mark_installed(manager, spec)

        manager.ensure_running(spec)

        bin_dir = str(manager.venv_bin_dir(spec))
        assert runner.popen_calls[0] == [
            f"{bin_dir}/viettts",
            "server",
            "--port",
            "8298",
        ]

    def test_raises_on_startup_when_proc_exits(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setattr(native_runtime.servers.time, "sleep", lambda _s: None)
        proc = _FakeProc(poll_results=[1])  # exits during startup
        runner = _FakeProcessRunner(listening=[False, False], proc=proc)
        manager = NativeRuntimeManager(tmp_path, runner)
        spec = _server_spec()
        _mark_installed(manager, spec)
        with pytest.raises(ProviderError, match="exited during startup"):
            manager.ensure_running(spec)

    def test_raises_on_startup_timeout(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setattr(native_runtime.servers, "_SERVER_STARTUP_TIMEOUT", 0.0)
        proc = _FakeProc()  # stays running, never listens
        runner = _FakeProcessRunner(listening=[False], proc=proc)
        manager = NativeRuntimeManager(tmp_path, runner)
        spec = _server_spec()
        _mark_installed(manager, spec)
        with pytest.raises(ProviderError, match="did not start listening"):
            manager.ensure_running(spec)

    def test_rejects_cli_spec(self, tmp_path: Path) -> None:
        manager = NativeRuntimeManager(tmp_path, _FakeProcessRunner())
        with pytest.raises(ProviderError, match="requires mode='server'"):
            manager.ensure_running(_cli_spec())


class TestRunInVenv:
    def test_runs_substituted_argv_when_installed(self, tmp_path: Path) -> None:
        runner = _FakeProcessRunner(run_codes=[0])
        manager = NativeRuntimeManager(tmp_path, runner)
        spec = _cli_spec()
        _mark_installed(manager, spec)

        code = manager.run_in_venv(spec, ["--text", "hello"], input=b"hi")

        assert code == 0
        venv_python = str(manager.venv_python(spec))
        # The CLI invocation: substituted cli_argv + extra_argv; stdin forwarded.
        assert runner.run_calls[-1] == [
            venv_python,
            "-m",
            "piper",
            "--text",
            "hello",
        ]
        assert runner.run_inputs[-1] == b"hi"

    def test_raises_when_not_installed(self, tmp_path: Path) -> None:
        runner = _FakeProcessRunner(which_map={"python3": "/usr/bin/python3"})
        manager = NativeRuntimeManager(tmp_path, runner)
        with pytest.raises(ProviderError, match="isn't installed"):
            manager.run_in_venv(_cli_spec(), ["x"])
        assert runner.run_calls == []  # no auto-install, no run

    def test_run_capture_returns_stdout_bytes(self, tmp_path: Path) -> None:
        runner = _FakeProcessRunner(run_codes=[0])
        runner.capture_stdout = b"WAVDATA"
        manager = NativeRuntimeManager(tmp_path, runner)
        spec = _cli_spec()
        _mark_installed(manager, spec)

        code, out = manager.run_capture_in_venv(spec, ["-f", "-"], input=b"hello")

        assert code == 0
        assert out == b"WAVDATA"
        assert runner.run_inputs[-1] == b"hello"

    def test_substitutes_bin_token_in_cli_argv(self, tmp_path: Path) -> None:
        runner = _FakeProcessRunner(run_codes=[0])
        manager = NativeRuntimeManager(tmp_path, runner)
        spec = _cli_spec(cli_argv=("{bin}/piper",))
        _mark_installed(manager, spec)

        manager.run_in_venv(spec, ["-m", "model.onnx"])

        bin_dir = str(manager.venv_bin_dir(spec))
        assert runner.run_calls[-1] == [f"{bin_dir}/piper", "-m", "model.onnx"]

    def test_rejects_server_spec(self, tmp_path: Path) -> None:
        manager = NativeRuntimeManager(tmp_path, _FakeProcessRunner())
        with pytest.raises(ProviderError, match="requires mode='cli'"):
            manager.run_in_venv(_server_spec(), [])


class TestShutdownAll:
    def test_terminates_tracked_servers(self, tmp_path: Path) -> None:
        proc = _FakeProc()
        runner = _FakeProcessRunner(listening=[False, True], proc=proc)
        manager = NativeRuntimeManager(tmp_path, runner)
        spec = _server_spec()
        _mark_installed(manager, spec)
        manager.ensure_running(spec)

        manager.shutdown_all()

        assert runner.terminated == [proc]

    def test_safe_when_no_servers(self, tmp_path: Path) -> None:
        manager = NativeRuntimeManager(tmp_path, _FakeProcessRunner())
        manager.shutdown_all()  # no error


class TestUninstall:
    def test_stops_tracked_server_and_removes_venv(self, tmp_path: Path) -> None:
        proc = _FakeProc()
        runner = _FakeProcessRunner(listening=[False, True], proc=proc)
        manager = NativeRuntimeManager(tmp_path, runner)
        spec = _server_spec()
        _mark_installed(manager, spec)
        manager.ensure_running(spec)  # now tracked
        assert manager.is_installed(spec)

        manager.uninstall(spec)

        assert runner.terminated == [proc]  # the tracked server was stopped
        assert not manager.venv_dir(spec).exists()  # venv deleted
        assert not manager.is_installed(spec)

    def test_idempotent_when_absent(self, tmp_path: Path) -> None:
        manager = NativeRuntimeManager(tmp_path, _FakeProcessRunner())
        manager.uninstall(_server_spec())  # no tracked server, no venv → no error

    def test_removes_venv_without_tracked_server(self, tmp_path: Path) -> None:
        runner = _FakeProcessRunner()
        manager = NativeRuntimeManager(tmp_path, runner)
        spec = _cli_spec()
        _mark_installed(manager, spec)

        manager.uninstall(spec)

        assert runner.terminated == []  # nothing was running
        assert not manager.venv_dir(spec).exists()

    def test_returns_what_the_remover_could_not_delete(self, tmp_path: Path) -> None:
        """Windows: files an ending process still held are reported, not swallowed."""
        held = tmp_path / "viettts" / "home" / "bin" / "engine.exe"

        class _Remover:
            def __init__(self) -> None:
                self.removed: list[Path] = []

            def remove(self, folder: Path) -> list[Path]:
                self.removed.append(folder)
                return [held]

        remover = _Remover()
        manager = NativeRuntimeManager(
            tmp_path, _FakeProcessRunner(), remover=remover  # type: ignore[arg-type]
        )
        spec = _server_spec()

        assert manager.uninstall(spec) == [held]
        assert remover.removed == [manager.venv_dir(spec)]

    def test_a_clean_removal_returns_nothing(self, tmp_path: Path) -> None:
        manager = NativeRuntimeManager(tmp_path, _FakeProcessRunner())
        spec = _cli_spec()
        _mark_installed(manager, spec)

        assert manager.uninstall(spec) == []


class _StubbornProc:
    """A process that ignores terminate(); ``exits_on_kill`` says whether a kill ends it."""

    pid = 4242

    def __init__(self, *, exits_on_kill: bool = True) -> None:
        self.exits_on_kill = exits_on_kill
        self.killed = False
        self.waits: list[float | None] = []

    def poll(self) -> int | None:
        return None

    def terminate(self) -> None:
        pass

    def kill(self) -> None:
        self.killed = True

    def wait(self, timeout: float | None = None) -> int:
        self.waits.append(timeout)
        if self.killed and self.exits_on_kill:
            return 1
        raise subprocess.TimeoutExpired("server", timeout or 0)


class TestSubprocessRunnerTerminate:
    def test_a_kill_is_waited_for(self) -> None:
        """Until it is reaped a killed process keeps its files locked on Windows, and an
        uninstall deletes them next."""
        proc = _StubbornProc()

        native_runtime.SubprocessRunner.terminate(proc)

        assert proc.killed and proc.waits == [5, 5]

    def test_a_process_a_kill_cannot_end_is_logged_not_raised(self) -> None:
        proc = _StubbornProc(exits_on_kill=False)

        native_runtime.SubprocessRunner.terminate(proc)  # no TimeoutExpired escapes

        assert proc.killed and len(proc.waits) == 2


class TestInstallLock:
    """Per-spec install lock serialises ensure_installed/uninstall for one runtime."""

    @pytest.fixture(autouse=True)
    def _no_fs_globs(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setattr(native_runtime.interpreter, "_PYTHON_SEARCH_GLOBS", ())
        monkeypatch.setattr(
            native_runtime.interpreter, "_WINDOWS_PYTHON_SEARCH_GLOBS", ()
        )

    def test_lock_is_per_spec_name(self, tmp_path: Path) -> None:
        manager = NativeRuntimeManager(tmp_path, _FakeProcessRunner())
        # Same name → same lock; different name → different lock.
        assert manager._install_lock(_server_spec()) is manager._install_lock(
            _server_spec()
        )
        assert manager._install_lock(_server_spec()) is not manager._install_lock(
            _cli_spec()
        )

    def test_lock_is_held_across_pip_install(self, tmp_path: Path) -> None:
        # The install lock must be held during the pip install (the slow step), so a concurrent
        # install/uninstall for the same runtime is serialised rather than corrupting the venv.
        holder: dict[str, Any] = {}

        class _Probe(_FakeProcessRunner):
            def run_capture(self, argv, **kwargs):
                holder["held"] = holder["mgr"]._install_lock(holder["spec"]).locked()
                return super().run_capture(argv, **kwargs)

        runner = _Probe(
            which_map={"python3": "/usr/bin/python3"},
            python_versions={"/usr/bin/python3": (3, 12)},
            run_codes=[0, 0, 0],
        )
        manager = NativeRuntimeManager(tmp_path, runner)
        spec = _server_spec()
        holder["mgr"], holder["spec"] = manager, spec

        manager.ensure_installed(spec)

        assert holder["held"] is True


class TestDefaultManagerIsOneObject:
    """The process-wide manager must be built exactly once, however many threads race for it.

    Each :class:`NativeRuntimeManager` owns its own ``_servers`` dict and ``_servers_lock`` —
    the lock whose entire job is stopping two callers double-spawning a fixed-port sidecar
    (viettts binds :8298). Two managers means two lock domains, so ``ensure_running`` on one
    cannot see the other's server: both spawn, the loser fails to bind, and its process is
    tracked by a manager the global no longer points at. Generation used to be sequential, so
    the first touch was always single-threaded; with a pool it is not.
    """

    def test_concurrent_first_touches_get_the_same_manager(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        import threading

        monkeypatch.setattr(native_runtime.manager, "_default_manager", None)
        built: list[NativeRuntimeManager] = []
        gate = threading.Barrier(4)
        real_init = NativeRuntimeManager.__init__

        def _slow_init(self, envs_dir, runner=None, **kwargs):
            # Widen the window the racing threads have to interleave in; without the lock this
            # makes the double-build reliable rather than a one-in-a-thousand flake.
            time.sleep(0.01)
            real_init(self, envs_dir, runner, **kwargs)
            built.append(self)

        monkeypatch.setattr(NativeRuntimeManager, "__init__", _slow_init)
        monkeypatch.setattr(
            native_runtime, "_addon_user_files_dir_for_test", None, raising=False
        )
        import omnia

        monkeypatch.setattr(omnia, "addon_user_files_dir", lambda: tmp_path)

        got: list[NativeRuntimeManager] = []
        lock = threading.Lock()

        def _touch() -> None:
            gate.wait()
            manager = native_runtime.default_manager()
            with lock:
                got.append(manager)

        threads = [threading.Thread(target=_touch) for _ in range(4)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()

        assert len(built) == 1, "the manager was constructed more than once"
        assert all(manager is got[0] for manager in got)


class TestNoWindowFlag:
    """L14: the SubprocessRunner suppresses the flashing console window on Windows."""

    @pytest.mark.skipif(
        sys.platform == "win32", reason="Windows defines CREATE_NO_WINDOW"
    )
    def test_no_window_is_noop_off_windows(self) -> None:
        # macOS/Linux subprocess has no CREATE_NO_WINDOW, so the guard defaults it to 0 (no-op).
        assert native_runtime.process._NO_WINDOW == 0

    @pytest.mark.skipif(
        sys.platform != "win32", reason="CREATE_NO_WINDOW is Windows-only"
    )
    def test_no_window_is_create_no_window_on_windows(self) -> None:
        assert native_runtime.process._NO_WINDOW == 0x08000000

    def test_run_passes_creationflags(self, monkeypatch) -> None:
        captured: dict = {}

        class _Completed:
            returncode = 0
            stdout = b""

        def fake_run(argv, **kwargs):
            captured.update(kwargs)
            return _Completed()

        monkeypatch.setattr(native_runtime.process.subprocess, "run", fake_run)
        native_runtime.SubprocessRunner().run(["echo", "hi"])
        assert captured["creationflags"] == native_runtime.process._NO_WINDOW

    def test_run_capture_passes_creationflags(self, monkeypatch) -> None:
        captured: dict = {}

        class _Completed:
            returncode = 0
            stdout = b"out"

        def fake_run(argv, **kwargs):
            captured.update(kwargs)
            return _Completed()

        monkeypatch.setattr(native_runtime.process.subprocess, "run", fake_run)
        native_runtime.SubprocessRunner().run_capture(["echo", "hi"])
        assert captured["creationflags"] == native_runtime.process._NO_WINDOW

    @pytest.mark.parametrize("method", ["run", "run_capture", "popen"])
    def test_children_do_not_inherit_python_steering_env(
        self, monkeypatch, method
    ) -> None:
        captured: dict = {}

        class _Completed:
            returncode = 0
            stdout = b""

        def fake(argv, **kwargs):
            captured.update(kwargs)
            return _Completed()

        monkeypatch.setattr(native_runtime.process.subprocess, "run", fake)
        monkeypatch.setattr(native_runtime.process.subprocess, "Popen", fake)
        monkeypatch.setenv("PYTHONPATH", "/anki/vendor")
        monkeypatch.setenv("PYTHONHOME", "/anki/python")
        monkeypatch.setenv("OMNIA_KEEP_ME", "1")

        getattr(native_runtime.SubprocessRunner(), method)(["child"])

        assert "PYTHONPATH" not in captured["env"]
        assert "PYTHONHOME" not in captured["env"]
        assert captured["env"]["OMNIA_KEEP_ME"] == "1"

    def test_popen_gives_the_server_a_stdin_pipe(self, monkeypatch) -> None:
        captured: dict = {}

        def fake_popen(argv, **kwargs):
            captured.update(kwargs)
            return object()

        monkeypatch.setattr(native_runtime.process.subprocess, "Popen", fake_popen)
        native_runtime.SubprocessRunner().popen(["server"])
        # Closed by the OS when Anki dies: a server watching it exits instead of lingering.
        assert captured["stdin"] == native_runtime.process.subprocess.PIPE

    def test_popen_passes_creationflags(self, monkeypatch) -> None:
        captured: dict = {}

        def fake_popen(argv, **kwargs):
            captured.update(kwargs)
            return object()

        monkeypatch.setattr(native_runtime.process.subprocess, "Popen", fake_popen)
        native_runtime.SubprocessRunner().popen(["server"])
        assert captured["creationflags"] == native_runtime.process._NO_WINDOW


class TestRegistry:
    @pytest.fixture(autouse=True)
    def _isolate_registry(self, monkeypatch: pytest.MonkeyPatch):
        # Each test gets a fresh registry so order / the real provider registrations don't leak.
        monkeypatch.setattr(native_runtime.spec, "NATIVE_RUNTIMES", {})

    def test_register_and_lookup(self) -> None:
        spec = _server_spec()
        assert register_native_runtime(spec) is spec
        assert lookup_native_runtime("viettts") == spec

    def test_lookup_unknown_returns_none(self) -> None:
        assert lookup_native_runtime("nope") is None

    def test_reregister_identical_spec_is_noop(self) -> None:
        register_native_runtime(_server_spec())
        register_native_runtime(_server_spec())  # same spec → no error
        assert len(available_native_runtimes()) == 1

    def test_reregister_different_spec_raises(self) -> None:
        register_native_runtime(_server_spec(port=8298))
        with pytest.raises(ValueError, match="already registered"):
            register_native_runtime(_server_spec(port=9000))

    def test_available_is_sorted_by_name(self) -> None:
        register_native_runtime(_server_spec())  # "viettts"
        register_native_runtime(_cli_spec())  # "piper"
        names = [spec.name for spec in available_native_runtimes()]
        assert names == ["piper", "viettts"]

    def test_by_section_groups_and_sorts(self) -> None:
        register_native_runtime(_server_spec())  # tts / viettts
        register_native_runtime(_cli_spec())  # tts / piper
        register_native_runtime(
            _cli_spec(name="llmthing", section="llm", label="LLM thing")
        )
        grouped = native_runtimes_by_section()
        assert list(grouped) == ["llm", "tts"]  # sections sorted
        assert [s.name for s in grouped["tts"]] == ["piper", "viettts"]
        assert [s.name for s in grouped["llm"]] == ["llmthing"]
