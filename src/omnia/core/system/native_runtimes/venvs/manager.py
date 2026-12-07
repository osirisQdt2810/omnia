"""The native-runtime manager (:class:`NativeRuntimeManager`): a venv per runtime (ADR-005).

It lays out and installs each runtime's venv, runs its one-shot CLI and admin commands, and
starts its server through :class:`~.servers.RuntimeServers`; the interpreter a venv is built
from comes from :class:`~.interpreter.BootstrapInterpreter`. Headless-importable:
``addon_user_files_dir`` is imported only inside :func:`default_manager`.
"""

from __future__ import annotations

import atexit
import os
import re
import threading
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from typing import Any, Optional

from omnia.core.components.logs import get_logger
from omnia.core.language.i18n import Text, tr
from omnia.core.providers.errors import ProviderError
from omnia.core.system.native_runtimes.folder_remover import FolderRemover
from omnia.core.system.native_runtimes.venvs.files import InstallMarker, RuntimeLog
from omnia.core.system.native_runtimes.venvs.interpreter import (
    BootstrapFeedback,
    BootstrapInterpreter,
)
from omnia.core.system.native_runtimes.venvs.process import (
    ProcessRunner,
    SubprocessRunner,
    output_tail,
)
from omnia.core.system.native_runtimes.venvs.servers import RuntimeServers
from omnia.core.system.native_runtimes.venvs.spec import NativeRuntimeSpec
from omnia.core.system.native_runtimes.venvs.standalone_python import StandalonePython
from omnia.core.system.network.pinned_download import DownloadFeedback, PinnedDownloader

_logger = get_logger("native_runtime")

# Windows-path seam. ``venv_python`` reads this module-level flag (not ``os.name`` inline) so
# tests can monkeypatch ``manager._IS_WINDOWS`` to exercise BOTH the POSIX (``bin/python``)
# and Windows (``Scripts/python.exe``) layouts on a single host.
_IS_WINDOWS = os.name == "nt"

# An argv token that is a placeholder and nothing else (``"{mode}"``). Only whole tokens are
# checked for being left unfilled: a placeholder embedded in a longer token is always one of the
# built-ins (``"{bin}/<tool>"``), and a literal brace inside a path is the user's business.
_PLACEHOLDER = re.compile(r"\{[a-z_]+\}")


class NativeRuntimeManager:
    """Create/cache per-provider venvs and run native-runtime sidecars (ADR-005).

    One manager owns the ``native_envs`` root and the set of sidecar servers it has started.
    All OS interaction goes through the injected :class:`ProcessRunner`, so behaviour is
    fully scriptable in tests. Errors are raised as :class:`ProviderError` with actionable,
    provider-named messages.
    """

    def __init__(
        self,
        envs_dir: Path,
        runner: ProcessRunner | None = None,
        *,
        host_python: str | None = None,
        standalone: StandalonePython | None = None,
        remover: FolderRemover | None = None,
    ) -> None:
        """Initialise the manager.

        Args:
            envs_dir: Root directory holding one subdirectory per provider venv.
            runner: Process/socket seam; defaults to a real :class:`SubprocessRunner`.
            host_python: Explicit bootstrap interpreter path; overrides PATH detection
                (mainly for tests).
            standalone: The pinned standalone CPython used when no host interpreter fits
                (ADR-051); None means no fallback. Only :func:`default_manager` passes one,
                so a manager built in a test can never reach the network.
            remover: Deletes a venv on uninstall; the default retries on Windows while the
                processes that ran from it are still ending.
        """
        self._envs_dir = envs_dir
        self._runner: ProcessRunner = (
            runner if runner is not None else SubprocessRunner()
        )
        self._interpreter = BootstrapInterpreter(
            self._runner, override=host_python, standalone=standalone
        )
        self._remover = remover or FolderRemover()
        self._servers = RuntimeServers(self._runner)
        # Per-spec.name install lock, serialising ensure_installed/uninstall for one runtime so a
        # concurrent install+install (double pip into the same venv) or install+uninstall (deleting
        # a venv mid-install) can't corrupt it. The guard protects the lazy creation of each lock.
        self._install_locks: dict[str, threading.Lock] = {}
        self._install_locks_guard = threading.Lock()
        # Register ONE process-exit cleanup for the manager, not one per launched sidecar: a
        # per-launch atexit.register would accumulate dead-Popen handlers on a crash-loop
        # (start → crash → restart …). shutdown_all terminates whatever is tracked at exit.
        atexit.register(self.shutdown_all)

    # -- interpreter / path resolution ----------------------------------------------------
    def host_python(
        self,
        min_python: tuple[int, int] = (3, 9),
        max_python: tuple[int, int] | None = None,
    ) -> str | None:
        """The best host interpreter inside the bounds (see :meth:`BootstrapInterpreter.host_python`)."""
        return self._interpreter.host_python(min_python, max_python)

    def bootstrap_python(
        self,
        spec: NativeRuntimeSpec,
        feedback: DownloadFeedback | None = None,
    ) -> str:
        """The interpreter ``spec``'s venv is built from (see :meth:`BootstrapInterpreter.resolve`).

        Called from the install path only, so a standalone download happens on the learner's
        Install click and never on a run path (ADR-015).
        """
        return self._interpreter.resolve(spec, feedback)

    def venv_dir(self, spec: NativeRuntimeSpec) -> Path:
        """Return the venv directory for ``spec`` (``envs_dir / spec.name``)."""
        return self._envs_dir / spec.name

    def venv_python(self, spec: NativeRuntimeSpec) -> Path:
        """Return the venv's python path, cross-platform.

        Reads the module-level ``_IS_WINDOWS`` seam (monkeypatchable in tests) rather than
        ``os.name`` inline, so both layouts are exercisable on one host:
        ``Scripts/python.exe`` on Windows, else ``bin/python``.
        """
        base = self.venv_dir(spec)
        if _IS_WINDOWS:
            return base / "Scripts" / "python.exe"
        return base / "bin" / "python"

    def venv_bin_dir(self, spec: NativeRuntimeSpec) -> Path:
        """Return the venv's console-scripts directory (``Scripts`` on Windows, else ``bin``).

        Reads the module-level ``_IS_WINDOWS`` seam so both layouts are exercisable on one host.
        """
        return self.venv_dir(spec) / ("Scripts" if _IS_WINDOWS else "bin")

    def venv_exe(self, spec: NativeRuntimeSpec, name: str) -> Path:
        """Resolve a console script ``name`` installed in ``spec``'s venv, cross-platform.

        Console scripts are the reliable cross-platform entry point for a runtime's own
        tools; on Windows they are ``Scripts/<name>.exe``, else ``bin/<name>``.
        """
        exe = f"{name}.exe" if _IS_WINDOWS else name
        return self.venv_bin_dir(spec) / exe

    def home_dir(self, spec: NativeRuntimeSpec) -> Path:
        """The runtime's own data folder, ``<venv>/home`` — the ``{home}`` placeholder.

        Inside the venv on purpose (ADR-029): what a runtime fetches for itself (engine builds,
        models) goes when the runtime is uninstalled.
        """
        return self.venv_dir(spec) / "home"

    def log(self, spec: NativeRuntimeSpec) -> RuntimeLog | None:
        """The server log of ``spec`` (``<venv>/logs/<log_name>``), or None without a log_name."""
        if not spec.log_name:
            return None
        return RuntimeLog(self.venv_dir(spec) / "logs" / spec.log_name)

    def _placeholders(self, spec: NativeRuntimeSpec) -> dict[str, str]:
        """The placeholder tokens every argv template of ``spec`` may use."""
        return {
            "{python}": str(self.venv_python(spec)),
            "{bin}": str(self.venv_bin_dir(spec)),
            "{home}": str(self.home_dir(spec)),
        }

    def _marker(self, spec: NativeRuntimeSpec) -> InstallMarker:
        return InstallMarker(self.venv_dir(spec))

    def _install_lock(self, spec: NativeRuntimeSpec) -> threading.Lock:
        """Return the (lazily-created) install lock for ``spec.name`` — one lock per runtime."""
        with self._install_locks_guard:
            lock = self._install_locks.get(spec.name)
            if lock is None:
                lock = threading.Lock()
                self._install_locks[spec.name] = lock
            return lock

    # -- install --------------------------------------------------------------------------
    def is_installed(self, spec: NativeRuntimeSpec) -> bool:
        """Return whether ``spec``'s venv exists AND its install marker is present."""
        return self.venv_python(spec).exists() and self._marker(spec).present()

    def is_current(self, spec: NativeRuntimeSpec) -> bool:
        """Installed with exactly ``spec``'s packages: else an update is due."""
        return self.is_installed(spec) and self._marker(spec).matches(spec.pip_packages)

    def ensure_installed(
        self,
        spec: NativeRuntimeSpec,
        on_progress: Callable[[str], None] | None = None,
        *,
        cancelled: Callable[[], bool] | None = None,
    ) -> None:
        """Idempotently create the venv and pip-install ``spec``'s packages.

        No-op if installed with ``spec``'s packages; with others (an older pin, or a same-version
        re-pin ``--upgrade`` alone calls "already satisfied"), they are force-reinstalled in the
        same venv, its ``home`` kept. Otherwise: find the interpreter (:meth:`bootstrap_python`),
        create the venv, ``pip install`` the packages, and write the install marker on success.
        ``on_progress`` (if given) receives short human-readable status strings, in Omnia's
        current language (the log keeps them as they were said).

        Args:
            spec: The provider runtime to install.
            on_progress: Optional callback for status updates.
            cancelled: Polled during the standalone-Python download (the slow part a host
                without Python pays); True stops it with nothing partial kept. The venv and
                pip steps are not interrupted by it: a caller checks it again once this returns.

        Raises:
            ProviderError: If no interpreter is available (see :meth:`bootstrap_python`), or
                venv creation / pip install returns a non-zero exit code.
            DownloadCancelledError: ``cancelled`` answered True during the Python download.
        """

        def _progress(message: Text) -> None:
            _logger.info("[%s] %s", spec.name, message)  # the English half
            if on_progress is not None:
                on_progress(tr(message))

        # Serialise per runtime (held across the install) so a concurrent ensure_installed sees
        # the finished install on entry, and an uninstall can't delete the venv mid-pip.
        with self._install_lock(spec):
            if self.is_current(spec):
                return
            updating = self.is_installed(spec)
            venv_python = str(self.venv_python(spec))
            if not updating:
                host_python = self.bootstrap_python(
                    spec, BootstrapFeedback(on_progress, cancelled)
                )

                venv_dir = self.venv_dir(spec)
                _progress(
                    Text(
                        "creating runtime environment at {path}",
                        "đang tạo môi trường runtime tại {path}",
                    ).format(path=venv_dir)
                )
                # ``--clear`` rebuilds from scratch: a prior failed install may have left a venv
                # built by another (too-old) interpreter, whose symlinks ``venv`` would REUSE
                # (only rewriting pyvenv.cfg), so pip would re-hit the version gate.
                code = self._runner.run(
                    [host_python, "-m", "venv", "--clear", str(venv_dir)]
                )
                if code != 0:
                    raise ProviderError(
                        Text(
                            "{name}: failed to create its runtime environment "
                            "(`python -m venv` exited {code}).",
                            "{name}: không tạo được môi trường runtime "
                            "(`python -m venv` thoát với mã {code}).",
                        ).format(name=spec.name, code=code)
                    )

                # Best-effort: a fresh venv's pip can be old (21.x); a failure is ignored.
                _progress(Text("updating pip", "đang cập nhật pip"))
                self._runner.run(
                    [venv_python, "-m", "pip", "install", "--upgrade", "pip"]
                )
            upgrade = ["--upgrade", "--force-reinstall"] if updating else []
            _progress(
                Text(
                    "installing {packages} (this may take a while)",
                    "đang cài {packages} (có thể mất một lúc)",
                ).format(packages=", ".join(spec.pip_packages))
            )
            code, output = self._runner.run_capture(
                [venv_python, "-m", "pip", "install", *upgrade, *spec.pip_packages],
                merge_stderr=True,
            )
            if code != 0:
                tail = output_tail(output)
                # pip's own words stay as pip said them, under the sentence.
                raise ProviderError(
                    Text(
                        "{name}: failed to install its packages (`pip install` exited "
                        "{code}).{tail}",
                        "{name}: không cài được các gói của nó (`pip install` thoát với mã "
                        "{code}).{tail}",
                    ).format(
                        name=spec.name, code=code, tail=f"\n{tail}" if tail else ""
                    )
                )

            self._marker(spec).write(spec.pip_packages)
            _progress(Text("runtime ready", "runtime đã sẵn sàng"))

    def uninstall(self, spec: NativeRuntimeSpec) -> list[Path]:
        """Stop ``spec``'s sidecar (if this manager started one) and delete its venv.

        Idempotent: a no-op if nothing is tracked and the venv is absent. Backs the GUI's
        "untick → delete the venv immediately" toggle so a disabled runtime frees its disk.
        Holds the per-spec install lock so it can't delete the venv while an install is running.

        Returns:
            What could not be deleted (see :class:`FolderRemover`), already logged; empty when
            the venv is gone. The install marker goes with the first attempt, so the runtime
            reads as not installed either way; the next install (``venv --clear``) removes
            what is left once nothing holds it.
        """
        with self._install_lock(spec):
            # Still under the install lock, so an install can't race the venv deletion.
            self.stop(spec)
            return self._remover.remove(self.venv_dir(spec))

    def require_installed(self, spec: NativeRuntimeSpec) -> None:
        """Raise an actionable error if ``spec`` is not installed (opt-in model, ADR-005).

        The run paths never auto-install: installing is an explicit user toggle (Phase C wires
        it). This keeps the slow, network-heavy first-run install out of the synthesis path.

        Public because a caller needs this check BEFORE it resolves anything expensive —
        downloading what a runtime will use, only to be told the runtime is off, is the exact
        inversion of the sentence above (ADR-015). The run paths
        below still call it themselves; this is a cheap early gate, not a replacement.

        Raises:
            ProviderError: If ``spec``'s venv is not installed.
        """
        if not self.is_installed(spec):
            raise ProviderError(
                Text(
                    "{label} isn't installed — enable it in Tools → Omnia → AI → "
                    "Settings → Native runtimes.",
                    "{label} chưa được cài — hãy bật nó trong Tools → Omnia → AI → "
                    "Cài đặt → Runtime cục bộ.",
                ).format(
                    label=spec.label
                )  # a pair: each half takes its own label
            )

    # -- server (mode='server') -----------------------------------------------------------
    def ensure_running(
        self,
        spec: NativeRuntimeSpec,
        *,
        extra: Mapping[str, str] | None = None,
        port: int | None = None,
    ) -> tuple[str, int]:
        """Ensure ``spec``'s sidecar server is listening; start it if needed.

        Reuses an already-listening server. Otherwise requires the venv to be installed
        (raising if not — installs are an explicit user toggle, never auto-run here), picks a
        port (``spec.port`` or a free one), launches ``server_argv`` (with ``{python}`` /
        ``{bin}`` / ``{home}`` / ``{host}`` / ``{port}`` substituted), polls until it listens,
        and tracks it for cleanup. With a ``log_name`` the server's output goes to its
        :meth:`log`, the previous run kept beside it.

        Args:
            spec: The server runtime.
            extra: More placeholders for this launch, keyed WITHOUT braces —
                ``{"mode": "cpu"}`` fills ``{mode}``. They never override the built-in ones.
            port: The port for this launch, over ``spec.port``: for a runtime whose port is
                chosen per machine and kept in its settings (omnia-infer) rather than fixed in
                its spec.

        Returns:
            The ``(host, port)`` the server listens on.

        Raises:
            ProviderError: If ``spec.mode`` is not ``"server"``, the runtime is not installed,
                or the server exits / does not start listening before the timeout.
            ValueError: The serve command names a placeholder nothing filled (a programming
                error: an ``extra`` the caller forgot).
        """
        if spec.mode != "server":
            raise ProviderError(  # i18n: keep (a programming error, not the learner's)
                f"{spec.name}: ensure_running requires mode='server', got {spec.mode!r}."
            )

        host = spec.host
        port = port or spec.port or self._servers.free_port()

        def launch() -> Any:
            # Under RuntimeServers' lock: nothing else can spawn this runtime meanwhile.
            self.require_installed(spec)
            # Built-ins last, so an extra can never override one.
            replacements = {f"{{{key}}}": value for key, value in (extra or {}).items()}
            replacements.update(self._placeholders(spec))
            replacements.update({"{host}": host, "{port}": str(port)})
            argv = self._substitute(spec.server_argv, replacements)
            log = self.log(spec)
            try:
                if log is None:
                    proc = self._runner.popen(argv)
                else:
                    log.rotate()
                    proc = self._runner.popen(argv, log=log.path)
            except OSError as exc:
                raise ProviderError(
                    Text(
                        "{name}: failed to start its server: {error}",
                        "{name}: không khởi động được server của nó: {error}",
                    ).format(name=spec.name, error=exc)
                ) from exc
            return proc

        return self._servers.ensure_running(spec, host, port, launch)

    # -- one-shot (mode='cli') ------------------------------------------------------------
    def _cli_argv(
        self, spec: NativeRuntimeSpec, extra_argv: Sequence[str]
    ) -> list[str]:
        """Build the full one-shot argv: substituted ``cli_argv`` + the per-call ``extra_argv``.

        Substitutes ``{python}`` (the venv python), ``{bin}`` (the venv scripts dir) and
        ``{home}`` in ``cli_argv``, then appends ``extra_argv``. Requires ``mode="cli"`` and an
        installed runtime (the run paths never auto-install — ADR-005 opt-in model).

        Raises:
            ProviderError: If ``spec.mode`` is not ``"cli"``, or the runtime is not installed.
        """
        if spec.mode != "cli":
            raise ProviderError(  # i18n: keep (a programming error, not the learner's)
                f"{spec.name}: run_in_venv requires mode='cli', got {spec.mode!r}."
            )
        self.require_installed(spec)
        argv = self._substitute(spec.cli_argv, self._placeholders(spec))
        return [*argv, *extra_argv]

    def run_in_venv(
        self,
        spec: NativeRuntimeSpec,
        extra_argv: Sequence[str],
        *,
        input: bytes | None = None,
    ) -> int:
        """Run ``spec``'s one-shot CLI in its venv and return the exit code.

        The argv contract is ``[*cli_argv-with-tokens-substituted, *extra_argv]``. ``input``
        (if given) is written to the child's stdin.

        Raises:
            ProviderError: If ``spec.mode`` is not ``"cli"``, or the runtime is not installed.
        """
        return self._runner.run(self._cli_argv(spec, extra_argv), input=input)

    def run_capture_in_venv(
        self,
        spec: NativeRuntimeSpec,
        extra_argv: Sequence[str],
        *,
        input: bytes | None = None,
    ) -> tuple[int, bytes]:
        """Run ``spec``'s one-shot CLI in its venv, returning ``(exit_code, stdout_bytes)``.

        Same argv contract as :meth:`run_in_venv`; ``input`` (if given) goes to stdin. Used by
        CLIs (e.g. the audio codec) that emit their output bytes on stdout.

        Raises:
            ProviderError: If ``spec.mode`` is not ``"cli"``, or the runtime is not installed.
        """
        return self._runner.run_capture(self._cli_argv(spec, extra_argv), input=input)

    # -- admin commands + stop ------------------------------------------------------------
    def run_tool(
        self,
        spec: NativeRuntimeSpec,
        argv: Sequence[str],
        *,
        stdin: bytes | None = None,
        on_line: Callable[[str], None] | None = None,
        cancelled: Callable[[], bool] | None = None,
    ) -> tuple[int, bytes]:
        """Run one admin command of an installed runtime, whatever its mode.

        For what a server runtime needs done besides serving — omnia-infer's ``init``,
        ``engines fetch``, ``token adopt`` — which ``cli_argv`` (one fixed command) cannot
        express. ``argv`` is the whole command and may use ``{python}``, ``{bin}`` and
        ``{home}``. A secret goes through ``stdin``, never ``argv``: an argument is visible to
        every process on the machine and lands in crash reports; stdin is not. Nothing here
        logs the argv, the stdin or the output.

        Args:
            spec: The installed runtime.
            argv: The command template.
            stdin: Bytes written to the command's stdin, which is then closed.
            on_line: Called with each output line as it arrives (stdout and stderr merged),
                for a progress display; runs on the calling thread.
            cancelled: Polled while the command runs, even while it prints nothing; once it
                answers True the command is killed and its exit code returned. The caller asks
                it again to tell a cancel from a failure.

        The runtime's ``{home}`` is created first: a command that only reads it (omnia-infer's
        ``capabilities``) would otherwise be the first to need it and fail on its absence.

        This does not take the install lock — a command can run for many minutes (a model
        download), and holding the lock would make a concurrent ``ensure_installed`` wait that
        long. A caller that runs tools keeps its own runtime from being uninstalled meanwhile.

        Returns:
            ``(exit_code, output)``; a non-zero code is the caller's to interpret.

        Raises:
            ProviderError: The runtime is not installed, or the command could not start.
            ValueError: ``argv`` names a placeholder nothing fills (a programming error).
        """
        self.require_installed(spec)
        command = self._substitute(argv, self._placeholders(spec))
        self.home_dir(spec).mkdir(parents=True, exist_ok=True)
        try:
            return self._runner.run_streaming(
                command, input=stdin, on_line=on_line, cancelled=cancelled
            )
        except OSError as exc:
            raise ProviderError(
                Text(
                    "{name}: could not run {tool}: {error}",
                    "{name}: không chạy được {tool}: {error}",
                ).format(name=spec.name, tool=Path(command[0]).name, error=exc)
            ) from exc

    def stop(self, spec: NativeRuntimeSpec) -> None:
        """Stop ``spec``'s server if this manager started it; the venv stays installed.

        A no-op when nothing is tracked — including a server another Anki started, which this
        manager never owned. The next :meth:`ensure_running` starts a fresh one.
        """
        self._servers.stop(spec)

    # -- cleanup --------------------------------------------------------------------------
    def shutdown_all(self) -> None:
        """Terminate every sidecar server this manager started (safe from ``atexit``)."""
        self._servers.shutdown_all()

    @staticmethod
    def _substitute(argv: Sequence[str], replacements: dict[str, str]) -> list[str]:
        """Substitute placeholder tokens (``{python}``, ``{bin}``, ``{home}``, …) in an argv.

        Replacement is by substring so a placeholder embedded in a larger argument is handled
        too — e.g. ``"{bin}/viettts"`` expands to ``"<venv>/bin/viettts"``, while a standalone
        ``"{port}"`` expands as before.

        One pass over each template token: a substituted VALUE is never scanned again, so a
        path or an ``extra`` value that happens to contain ``{python}`` stays as it is.

        Raises:
            ValueError: A token that is only a placeholder (``"{mode}"``) has no value — it
                would otherwise reach the child literally, and fail there with a message about
                an argument nobody typed.
        """
        result: list[str] = []
        for token in argv:
            if _PLACEHOLDER.fullmatch(token) and token not in replacements:
                raise ValueError(f"no value for the argv placeholder {token}")
            result.append(
                _PLACEHOLDER.sub(
                    lambda match: replacements.get(match.group(0), match.group(0)),
                    token,
                )
            )
        return result


# Lazily-built process-wide manager rooted at ``user_files/native_envs``. Not constructed at
# import (would pull in Anki paths); callers go through ``default_manager``.
_default_manager: Optional[NativeRuntimeManager] = None


_default_manager_guard = threading.Lock()


def default_manager() -> NativeRuntimeManager:
    """Return the process-wide manager rooted at ``<user_files>/native_envs``.

    Lazily built on first call. ``addon_user_files_dir`` is imported here (not at module
    top) so this module stays ``aqt``-free and headless-importable.

    Built under a lock, and the lock is load-bearing rather than tidy. Two generation workers
    first-touching this at the same moment (a level with two fields needing the audio codec)
    would otherwise each construct a manager, and each manager owns its OWN :class:`RuntimeServers`
    and the lock inside it — the very lock that exists so two callers cannot double-spawn a
    fixed-port sidecar. Split across two managers, ``ensure_running`` on one cannot see the
    other's server: both spawn, the loser fails to bind its port, and its process is tracked by a
    manager the global no longer points at.
    """
    global _default_manager
    with _default_manager_guard:
        if _default_manager is None:
            from omnia import addon_user_files_dir

            envs_dir = addon_user_files_dir() / "native_envs"
            envs_dir.mkdir(parents=True, exist_ok=True)
            _default_manager = NativeRuntimeManager(
                envs_dir,
                standalone=StandalonePython(envs_dir / "_python", PinnedDownloader()),
            )
        return _default_manager
