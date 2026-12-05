"""Sidecar-venv manager for native-runtime providers (ADR-005).

Some providers need a **native** runtime that cannot be vendored or installed into Anki's
frozen interpreter: ``piper`` needs ``onnxruntime`` (compiled C++), ``viet-tts`` needs
PyTorch. Per ADR-005 these run as out-of-process sidecars inside an add-on-managed,
per-provider virtualenv under ``user_files/native_envs/<provider>/``. The venv's own
interpreter owns the native ABI, so the wheels match by construction and a bad install /
crash stays isolated from Anki.

This module is the :class:`NativeRuntimeManager` seam plus its data + injection points. It
is **pure-Python and headless-importable**: it imports no ``aqt``/``anki`` at module top
(``addon_user_files_dir`` is lazy-imported only inside :func:`default_manager`) and all
subprocess/socket work lives behind the injectable :class:`ProcessRunner`, so the manager
is fully unit-testable with a fake runner — no real venv, pip, or network in tests.

A venv is built from a host interpreter when one fits the runtime's bounds; when none does, the
manager given a :class:`~omnia.core.runtime.standalone_python.StandalonePython` (the default one
is) downloads a pinned standalone CPython on the install click and builds from that (ADR-051).

viet-tts (server mode) and piper (cli mode) run through this manager. Installing is an
**explicit, opt-in** user toggle (the GUI in Phase C); the synthesis/run paths never
auto-install — they raise a clear "enable it in Advanced" :class:`ProviderError` when the
runtime is absent. A registry (:data:`NATIVE_RUNTIMES`) lets the GUI enumerate runtimes
grouped by section.
"""

from __future__ import annotations

import atexit
import glob
import os
import re
import shutil
import socket
import subprocess
import threading
import time
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Optional, Protocol, runtime_checkable

from omnia.core.i18n import Text, tr
from omnia.core.logging import get_logger
from omnia.core.network.pinned_download import DownloadFeedback, PinnedDownloader
from omnia.core.providers.errors import ProviderError
from omnia.core.runtime.folder_remover import FolderRemover
from omnia.core.runtime.runtime_log import RuntimeLog
from omnia.core.runtime.standalone_python import StandalonePython

_logger = get_logger("native_runtime")

# Windows-path seam. ``venv_python`` reads this module-level flag (not ``os.name`` inline) so
# tests can monkeypatch ``native_runtime._IS_WINDOWS`` to exercise BOTH the POSIX
# (``bin/python``) and Windows (``Scripts/python.exe``) layouts on a single host.
_IS_WINDOWS = os.name == "nt"

# Suppress the flashing console window a child process pops on Windows (pip/venv/piper). The
# flag only exists on Windows, so ``getattr`` defaults it to 0 (a no-op) on macOS/Linux.
_NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)

# Marker file written into a venv once its pip install has fully succeeded; its presence (plus
# the venv python) is what :meth:`NativeRuntimeManager.is_installed` checks, so a half-finished
# install (process killed mid-pip) is correctly treated as not-installed and redone.
_INSTALL_MARKER = ".omnia-installed"


def _tail(output: bytes, max_chars: int = 1200) -> str:
    """Decode the last chunk of captured child output, for surfacing in an error message.

    pip's failure reason (e.g. "Could not find a version that satisfies torch") is in the last
    lines, so we keep the tail (trimmed to ``max_chars``) rather than the whole, often-huge log.
    """
    text = output.decode("utf-8", "replace").strip()
    return ("…" + text[-max_chars:]) if len(text) > max_chars else text


# How long :meth:`NativeRuntimeManager.ensure_running` polls for the sidecar server to start
# listening, and the gap between polls. Mirrors the viet-tts deadline-loop shape.
_SERVER_STARTUP_TIMEOUT = 120.0
_SERVER_POLL_INTERVAL = 0.5

# Bootstrap-interpreter preference, BEST FIRST. Native runtime deps (PyTorch, onnxruntime) lag the
# newest CPython by a release or two, so a bleeding-edge interpreter (e.g. 3.14, no wheels yet →
# ``pip install`` fails) is a WORSE choice than an established minor. ``host_python`` uses this
# both as the ``which`` probe-name list AND (via the derived versions below) as the selection
# ranking: a candidate whose minor is listed here ranks by its index (3.13 best … 3.9 last
# established); any minor NOT listed — a too-new 3.14, or whatever generic ``python3``/``python``
# resolves to — ranks AFTER all of these, a last resort used only when no established minor exists.
_PREFERRED_HOST_PYTHONS = (
    "python3.13",
    "python3.12",
    "python3.11",
    "python3.10",
    "python3.9",
)


def _preferred_host_versions() -> tuple[tuple[int, int], ...]:
    """Parse the ``(major, minor)`` versions from ``_PREFERRED_HOST_PYTHONS`` (best first).

    Derived so the probe-name list and the selection ranking never drift; reads the module-level
    tuple by name so tests can monkeypatch ``_PREFERRED_HOST_PYTHONS``.
    """
    versions: list[tuple[int, int]] = []
    for name in _PREFERRED_HOST_PYTHONS:
        major, _, minor = name.removeprefix("python").partition(".")
        versions.append((int(major), int(minor)))
    return tuple(versions)


# Common install locations to glob for a host Python *off* PATH. Anki's app subprocess PATH on
# macOS is minimal (often only ``/usr/bin/python3``, which is 3.9.6 and too old for some runtimes),
# so a user's Homebrew / MacPorts / python.org interpreter won't be on PATH. Globbing these lets
# ``host_python`` still find a suitable interpreter. POSIX-only; Windows has its own list below.
# Tests monkeypatch this to ``()`` to stay hermetic.
_PYTHON_SEARCH_GLOBS = (
    "/opt/homebrew/bin/python3.*",
    "/usr/local/bin/python3.*",
    "/opt/local/bin/python3.*",
    "/Library/Frameworks/Python.framework/Versions/3.*/bin/python3",
    "/usr/bin/python3.*",
)

# The Windows counterpart, as ``(environment variable, pattern under it)``. On Windows ``py`` and
# ``python`` both answer with the NEWEST interpreter, so a runtime with a ceiling (kokoro needs
# < 3.13) could never reach the 3.12 installed beside a 3.13 without looking in the folders the
# installers use: python.org per-user, python.org all-users, and the Python install manager.
# Anchored on environment variables (never a hard-coded drive or user name); tests monkeypatch
# this to ``()`` or point the variables at a temp dir.
_WINDOWS_PYTHON_SEARCH_GLOBS: tuple[tuple[str, str], ...] = (
    ("LOCALAPPDATA", "Programs/Python/Python3*/python.exe"),
    ("ProgramFiles", "Python3*/python.exe"),
    ("LOCALAPPDATA", "Python/pythoncore-3.*/python.exe"),
)

# How often a cancellable tool run asks whether the learner gave up. A child that prints nothing
# for minutes (pip resolving, a silent download) is still ended within this long of the click.
_CANCEL_POLL_SECONDS = 0.25

# An argv token that is a placeholder and nothing else (``"{mode}"``). Only whole tokens are
# checked for being left unfilled: a placeholder embedded in a longer token is always one of the
# built-ins (``"{bin}/piper"``), and a literal brace inside a path is the user's business.
_PLACEHOLDER = re.compile(r"\{[a-z_]+\}")

# Interpreter-steering variables a child must not inherit. Anki (or whoever launched it) may set
# them for its OWN bundled interpreter; inherited by the host Python that builds a venv, by pip, or
# by a sidecar, they point that interpreter at Anki's stdlib / vendored packages instead of its own.
_STRIPPED_CHILD_ENV = ("PYTHONPATH", "PYTHONHOME")


def _feed_stdin(stdin: Any, data: bytes | None) -> None:
    """Write ``data`` to a child's stdin and close it (a closed pipe is the child's EOF)."""
    if stdin is None:
        return
    try:
        if data:
            stdin.write(data)
    except OSError:  # the child exited without reading; its exit code says why
        _logger.debug("child closed stdin before reading it", exc_info=True)
    finally:
        try:
            stdin.close()
        except OSError:
            _logger.debug("closing a child's stdin failed", exc_info=True)


def _kill_when_cancelled(
    proc: Any, cancelled: Callable[[], bool], finished: threading.Event
) -> None:
    """Kill ``proc`` once ``cancelled()`` answers True, unless ``finished`` is set first."""
    while not finished.wait(_CANCEL_POLL_SECONDS):
        if cancelled():
            if proc.poll() is None:
                proc.kill()
            return


def _within(version: tuple[int, int], spec: NativeRuntimeSpec) -> bool:
    """Whether ``version`` satisfies ``spec``'s ``min_python`` floor and ``max_python`` ceiling."""
    if version < spec.min_python:
        return False
    return spec.max_python is None or version < spec.max_python


def _child_env() -> dict[str, str]:
    """The environment every runtime child gets: ours, minus :data:`_STRIPPED_CHILD_ENV`."""
    return {k: v for k, v in os.environ.items() if k not in _STRIPPED_CHILD_ENV}


@dataclass(frozen=True)
class NativeRuntimeSpec:
    """Declarative description of one native-runtime provider's sidecar venv.

    Pure data — what to install, how to launch, where it listens, and how to present it in
    the GUI. The manager turns this into a venv + a process. ``server_argv`` / ``cli_argv``
    are *templates* whose placeholder tokens are substituted at launch (see the field docs
    and the manager methods).

    Attributes:
        name: Provider id; also the venv directory name (e.g. ``"viettts"``).
        section: GUI grouping key (e.g. ``"tts"`` / ``"llm"``) — which area's Advanced panel
            lists this runtime.
        label: Human-readable name shown in the GUI (e.g. ``"Piper (offline neural, local)"``).
        pip_packages: Packages to ``pip install`` into the venv.
        mode: ``"server"`` (a persistent localhost server) or ``"cli"`` (one-shot command).
        size_hint: Human-readable download size the user is about to fetch (e.g. ``"~50 MB"``,
            ``"~2 GB"``), shown next to the enable toggle.
        server_argv: argv template for ``mode="server"``. Supports the placeholder tokens
            ``{python}`` (the venv python), ``{bin}`` (the venv scripts dir), ``{home}`` (the
            runtime's data folder inside the venv), ``{host}`` and ``{port}``, plus whatever
            the caller passes to ``ensure_running(extra=...)`` (e.g. ``{mode}``), substituted
            per-launch.
        cli_argv: argv template for ``mode="cli"``. Supports ``{python}``, ``{bin}`` and
            ``{home}``; caller-supplied ``extra_argv`` is appended after it (see
            ``run_in_venv`` / ``run_capture_in_venv``).
        host: Bind/connect host for ``mode="server"``.
        port: Fixed port, or ``0`` to let the manager/caller pick a free one.
        min_python: Minimum host-Python ``(major, minor)`` the runtime's packages require.
            The manager only bootstraps the venv from an interpreter ``>=`` this. Defaults to
            ``(3, 9)`` (Anki's minimum); a provider whose package needs newer (e.g. viet-tts
            requires ``>=3.10``) sets it explicitly.
        max_python: EXCLUSIVE upper bound on the host-Python ``(major, minor)``, or None for
            no ceiling. For a runtime whose package caps the interpreter (kokoro declares
            ``<3.13``): without it the bootstrap would pick the best-ranked 3.13 and pip would
            reject the package with no hint that a 3.12 sitting next to it would have worked.
        log_name: File name of the server's log under ``<venv>/logs`` (e.g. ``"gateway.log"``),
            or ``""`` to discard its output as before. See :class:`RuntimeLog`.
    """

    name: str
    pip_packages: tuple[str, ...]
    mode: str
    section: str = ""
    label: str = ""
    size_hint: str = ""
    server_argv: tuple[str, ...] = ()
    cli_argv: tuple[str, ...] = ()
    host: str = "127.0.0.1"
    port: int = 0
    min_python: tuple[int, int] = (3, 9)
    max_python: Optional[tuple[int, int]] = None
    log_name: str = ""

    def __post_init__(self) -> None:
        if (
            not isinstance(self.min_python, tuple)
            or len(self.min_python) != 2
            or not all(isinstance(part, int) for part in self.min_python)
        ):
            raise ValueError(
                f"NativeRuntimeSpec {self.name!r}: min_python must be a (major, minor) "
                f"int tuple, got {self.min_python!r}"
            )
        if self.max_python is not None and (
            not isinstance(self.max_python, tuple)
            or len(self.max_python) != 2
            or not all(isinstance(part, int) for part in self.max_python)
            or self.max_python <= self.min_python
        ):
            raise ValueError(
                f"NativeRuntimeSpec {self.name!r}: max_python must be a (major, minor) "
                f"int tuple above min_python, got {self.max_python!r}"
            )
        if self.mode not in ("server", "cli"):
            raise ValueError(
                f"NativeRuntimeSpec {self.name!r}: mode must be 'server' or 'cli', "
                f"got {self.mode!r}"
            )
        if not self.section:
            raise ValueError(
                f"NativeRuntimeSpec {self.name!r}: section must be non-empty"
            )
        if not self.label:
            raise ValueError(
                f"NativeRuntimeSpec {self.name!r}: label must be non-empty"
            )
        if self.mode == "server" and not self.server_argv:
            raise ValueError(
                f"NativeRuntimeSpec {self.name!r}: mode='server' requires server_argv"
            )
        if self.mode == "cli" and not self.cli_argv:
            raise ValueError(
                f"NativeRuntimeSpec {self.name!r}: mode='cli' requires cli_argv"
            )
        if self.log_name and (
            Path(self.log_name).name != self.log_name or self.log_name in (".", "..")
        ):
            raise ValueError(
                f"NativeRuntimeSpec {self.name!r}: log_name must be a bare file name, "
                f"got {self.log_name!r}"
            )


# Process-wide registry of declared native runtimes, keyed by ``spec.name``. Providers
# register their spec at import time (see viettts.py / piper.py); the GUI enumerates the
# registry to render the Advanced "native runtimes" panel per section.
NATIVE_RUNTIMES: dict[str, NativeRuntimeSpec] = {}


def register_native_runtime(spec: NativeRuntimeSpec) -> NativeRuntimeSpec:
    """Register ``spec`` under ``spec.name`` and return it (so it can be assigned inline).

    Re-registering the identical spec is a no-op (import-order safe). Registering a different
    spec under a name already taken is a programming error and raises.

    Raises:
        ValueError: If ``spec.name`` is already registered with a *different* spec.
    """
    existing = NATIVE_RUNTIMES.get(spec.name)
    if existing is not None and existing != spec:
        raise ValueError(
            f"native runtime {spec.name!r} already registered with a different spec"
        )
    NATIVE_RUNTIMES[spec.name] = spec
    return spec


def native_runtime(name: str) -> NativeRuntimeSpec | None:
    """Return the registered spec for ``name``, or None if unknown."""
    return NATIVE_RUNTIMES.get(name)


def available_native_runtimes() -> list[NativeRuntimeSpec]:
    """Return every registered spec, sorted by name (stable order for the GUI)."""
    return sorted(NATIVE_RUNTIMES.values(), key=lambda spec: spec.name)


def native_runtimes_by_section() -> dict[str, list[NativeRuntimeSpec]]:
    """Return registered specs grouped by ``section`` (each list sorted by name).

    The mapping is sorted by section, then by name within a section, so the GUI renders a
    deterministic layout.
    """
    grouped: dict[str, list[NativeRuntimeSpec]] = {}
    for spec in available_native_runtimes():
        grouped.setdefault(spec.section, []).append(spec)
    return {section: grouped[section] for section in sorted(grouped)}


@runtime_checkable
class ProcessRunner(Protocol):
    """Injected seam over the OS so the manager is unit-testable without real processes.

    A fake implementation lets tests script ``which``/``run``/``popen``/``is_listening``
    return values and assert the exact argv recorded, with no subprocess or socket. The
    concrete :class:`SubprocessRunner` provides the real stdlib-backed behaviour.
    """

    def which(self, exe: str) -> str | None:
        """Resolve ``exe`` to a full path on PATH, or None if not found."""
        ...

    def python_version(self, exe: str) -> tuple[int, int] | None:
        """Return ``exe``'s ``(major, minor)`` version, or None if it can't be determined."""
        ...

    def run(
        self,
        argv: Sequence[str],
        *,
        input: bytes | None = None,
        timeout: float | None = None,
    ) -> int:
        """Run ``argv`` to completion and return its exit code (venv create / pip install).

        ``input`` (if given) is written to the child's stdin (e.g. piper reads text on stdin).
        """
        ...

    def run_capture(
        self,
        argv: Sequence[str],
        *,
        input: bytes | None = None,
        timeout: float | None = None,
        merge_stderr: bool = False,
    ) -> tuple[int, bytes]:
        """Run ``argv`` to completion, returning ``(exit_code, captured_bytes)``.

        Used by one-shot CLIs that emit their output (e.g. WAV bytes) on stdout. ``input``
        (if given) is written to the child's stdin. ``merge_stderr`` folds the child's stderr
        into the captured stream (for surfacing an install error) — still captured, never
        written to the real stderr (which would trip Anki's crash dialog).
        """
        ...

    def popen(self, argv: Sequence[str], *, log: Path | None = None) -> Any:
        """Spawn ``argv`` as a long-lived process.

        ``log`` (if given) receives the child's stdout and stderr, appended; otherwise both are
        discarded. Returns a handle exposing ``.poll()``/``.terminate()``/``.wait()``/
        ``.kill()`` (e.g. :class:`subprocess.Popen`); used for the persistent server.
        """
        ...

    def run_streaming(
        self,
        argv: Sequence[str],
        *,
        input: bytes | None = None,
        on_line: Callable[[str], None] | None = None,
        cancelled: Callable[[], bool] | None = None,
    ) -> tuple[int, bytes]:
        """Run ``argv`` to completion, handing each output line to ``on_line`` as it arrives.

        stderr is folded into stdout (captured, never inherited). ``input`` (if given) is
        written to the child's stdin, which is then closed. ``cancelled`` (if given) is polled
        while the child runs, silent or not; once it answers True the child is killed and its
        exit code returned. Returns ``(exit_code, output)``.
        """
        ...

    def is_listening(self, host: str, port: int, timeout: float = 1.0) -> bool:
        """Return whether a TCP listener accepts a connection at ``host:port``."""
        ...


class SubprocessRunner:
    """Concrete :class:`ProcessRunner` backed by stdlib ``subprocess``/``shutil``/``socket``.

    Mirrors viet-tts's ``_is_listening``/``_terminate`` logic so the sidecar lifecycle is
    identical to the existing, proven pattern.
    """

    def which(self, exe: str) -> str | None:
        return shutil.which(exe)

    def python_version(self, exe: str) -> tuple[int, int] | None:
        # Probe the interpreter itself (its filename can lie about the real version). Capture
        # everything; never inherit stderr — writing to the real stderr inside Anki trips its
        # crash dialog. Any failure (missing exe, non-zero exit, unparseable output) → None.
        code, out = self.run_capture(
            [exe, "-c", "import sys; print(sys.version_info[0], sys.version_info[1])"],
            merge_stderr=False,
        )
        if code != 0:
            return None
        parts = out.decode("utf-8", "replace").split()
        if len(parts) < 2:
            return None
        try:
            return int(parts[0]), int(parts[1])
        except ValueError:
            return None

    def run(
        self,
        argv: Sequence[str],
        *,
        input: bytes | None = None,
        timeout: float | None = None,
    ) -> int:
        # Silence child output: inside Anki, writing to stderr triggers its crash dialog
        # (see core/logging docstring); progress is surfaced via on_progress, not the pipes.
        completed = subprocess.run(
            list(argv),
            input=input,
            timeout=timeout,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            creationflags=_NO_WINDOW,
            env=_child_env(),
            check=False,
        )
        return completed.returncode

    def run_capture(
        self,
        argv: Sequence[str],
        *,
        input: bytes | None = None,
        timeout: float | None = None,
        merge_stderr: bool = False,
    ) -> tuple[int, bytes]:
        # Capture stdout (e.g. WAV bytes); fold stderr into it when merge_stderr (to surface an
        # install error). Either way stderr is NEVER inherited — writing to the real stderr
        # inside Anki trips its crash dialog (see ``run``).
        completed = subprocess.run(
            list(argv),
            input=input,
            timeout=timeout,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT if merge_stderr else subprocess.DEVNULL,
            creationflags=_NO_WINDOW,
            env=_child_env(),
            check=False,
        )
        return completed.returncode, completed.stdout or b""

    def popen(
        self, argv: Sequence[str], *, log: Path | None = None
    ) -> subprocess.Popen[bytes]:
        # stdin is a pipe nobody writes to: it closes when this process dies, however it dies,
        # which is how a server that watches its stdin (kokoro's) knows to exit instead of being
        # orphaned by an Anki crash. A server that never reads stdin is unaffected.
        if log is None:
            return subprocess.Popen(
                list(argv),
                stdin=subprocess.PIPE,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                creationflags=_NO_WINDOW,
                env=_child_env(),
            )
        # The child gets its own copy of the descriptor; ours closes as soon as it is spawned.
        with log.open("ab") as sink:
            return subprocess.Popen(
                list(argv),
                stdin=subprocess.PIPE,
                stdout=sink,
                stderr=subprocess.STDOUT,
                creationflags=_NO_WINDOW,
                env=_child_env(),
            )

    def run_streaming(
        self,
        argv: Sequence[str],
        *,
        input: bytes | None = None,
        on_line: Callable[[str], None] | None = None,
        cancelled: Callable[[], bool] | None = None,
    ) -> tuple[int, bytes]:
        # Unbuffered, or a Python child's progress lines sit in its pipe buffer and all arrive
        # at the end — the opposite of what streaming them is for.
        env = _child_env()
        env["PYTHONUNBUFFERED"] = "1"
        proc = subprocess.Popen(
            list(argv),
            stdin=subprocess.PIPE if input is not None else subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            creationflags=_NO_WINDOW,
            env=env,
        )
        # stdin is written from its own thread: a child that prints before it reads would
        # otherwise fill the stdout pipe while we block on a stdin write nobody is draining.
        feeder = threading.Thread(
            target=_feed_stdin, args=(proc.stdin, input), daemon=True
        )
        feeder.start()
        # The read below blocks for as long as the child prints nothing, so a Cancel cannot be
        # noticed there: a watcher polls it and kills the child, which ends the read.
        finished = threading.Event()
        watcher: threading.Thread | None = None
        if cancelled is not None:
            watcher = threading.Thread(
                target=_kill_when_cancelled,
                args=(proc, cancelled, finished),
                daemon=True,
            )
            watcher.start()
        output = bytearray()
        try:
            assert proc.stdout is not None  # stdout=PIPE above
            for raw in iter(proc.stdout.readline, b""):
                output.extend(raw)
                if on_line is not None:
                    on_line(raw.decode("utf-8", "replace").rstrip("\r\n"))
            code = proc.wait()
        finally:
            # A callback that raised (or an interrupt) must not leave the child running.
            if proc.poll() is None:
                proc.kill()
                proc.wait()
            if proc.stdout is not None:
                proc.stdout.close()
            finished.set()
            feeder.join(timeout=5)
            if watcher is not None:
                watcher.join(timeout=5)
        return code, bytes(output)

    def is_listening(self, host: str, port: int, timeout: float = 1.0) -> bool:
        try:
            with socket.create_connection((host, port), timeout=timeout):
                return True
        except OSError:
            return False

    @staticmethod
    def free_port() -> int:
        """Bind an ephemeral port, then release it, returning the number the OS assigned.

        There is an unavoidable bind/connect race, but it is the standard portable way to
        find a free port and matches how the sidecar would otherwise be started.
        """
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.bind(("127.0.0.1", 0))
            return int(sock.getsockname()[1])

    @staticmethod
    def terminate(proc: Any) -> None:
        """Politely terminate ``proc``, escalating to kill if it does not exit in time.

        The kill is waited for too: until the process is reaped its files stay locked on
        Windows, and an uninstall deletes them next.
        """
        if proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()
                try:
                    proc.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    # A kill cannot be refused; only a process wedged in a driver gets here.
                    _logger.warning("process %s did not exit after a kill", proc.pid)


class _ProgressFeedback(DownloadFeedback):
    """Forwards a bootstrap download's progress lines to ``ensure_installed``'s callback.

    Cancels when the install it belongs to was given a ``cancelled`` check that says so (the
    omnia-infer row's Cancel); without one it never does, and a download nobody can stop is still
    bounded by its pinned size.
    """

    def __init__(
        self,
        on_progress: Callable[[str], None] | None,
        cancelled: Callable[[], bool] | None = None,
    ) -> None:
        self._on_progress = on_progress
        self._cancelled = cancelled

    def report(self, message: str) -> None:
        if self._on_progress is not None:
            self._on_progress(tr(message))

    def cancelled(self) -> bool:
        return self._cancelled is not None and self._cancelled()


@dataclass
class _Server:
    """A sidecar server this manager started, tracked for reuse and cleanup."""

    spec: NativeRuntimeSpec
    proc: Any
    host: str
    port: int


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
        self._host_python_override = host_python
        self._standalone = standalone
        self._remover = remover or FolderRemover()
        self._servers: dict[str, _Server] = {}
        # Guards the check-then-act in ensure_running (and every _servers read/mutation) so two
        # concurrent callers can't double-spawn a fixed-port sidecar (e.g. viettts:8298) — the
        # second would fail to bind and clobber the tracking of the live one.
        self._servers_lock = threading.Lock()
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
        """Detect a bootstrap interpreter to create the venv (NOT Anki's frozen one).

        An explicit ``host_python`` override wins unconditionally (an explicit/test choice; no
        version check). Otherwise the manager discovers candidate interpreters — PATH names via
        ``runner.which`` (preferred minors, then ``python3``/``python``, plus ``py`` on Windows),
        then common off-PATH install locations (see :meth:`_glob_python_candidates`) — probes each
        one's real version, keeps only those ``>= min_python`` (the hard floor), and returns the
        BEST-RANKED.

        Ranking favours an *established* minor over a bleeding-edge one: native deps (PyTorch,
        onnxruntime) lag CPython, so a freshly-released 3.14 with no wheels is worse than 3.13.
        A candidate whose minor is in ``_PREFERRED_HOST_PYTHONS`` ranks by its index there (3.13
        best … 3.9 last); any other minor (a too-new 3.14, or whatever generic ``python3``
        resolves to) ranks after all of them — a last resort. Probing real versions (not
        filenames) is what lets this skip Anki's minimal-PATH ``/usr/bin/python3`` (3.9.6) and
        pick a newer Homebrew/MacPorts/python.org interpreter for a runtime that needs ``>=3.10``.

        Args:
            min_python: Minimum acceptable ``(major, minor)`` (the hard floor).
            max_python: EXCLUSIVE ceiling, or None for none. A candidate at or above it is
                dropped before ranking, so a capped runtime gets the best interpreter it can
                actually install into rather than the best one overall.

        Returns:
            The interpreter path, or None when no candidate fits the bounds.
        """
        if self._host_python_override:
            return self._host_python_override

        preferred = _preferred_host_versions()
        last_resort = len(preferred)

        def rank(version: tuple[int, int]) -> int:
            try:
                return preferred.index(version)
            except ValueError:
                return last_resort

        # Each entry is (rank, discovery_index, path); discovery order is the tie-breaker so a
        # which-name beats a glob hit at the same minor. Probe each interpreter exactly once.
        qualifying: list[tuple[int, int, str]] = []
        for index, path in enumerate(self._python_candidates()):
            version = self._runner.python_version(path)
            if version is None or version < min_python:
                continue
            if max_python is not None and version >= max_python:
                continue
            qualifying.append((rank(version), index, path))
        if not qualifying:
            return None
        return min(qualifying)[2]

    def _python_candidates(self) -> list[str]:
        """Build the de-duplicated list of host-Python paths to probe (discovery order).

        PATH names (via ``runner.which``) come first, then the off-PATH glob hits (see
        :meth:`_glob_python_candidates`). Paths are de-duplicated (resolving symlinks where cheap)
        while preserving first-seen order. Ordering here is only a tie-breaker — final preference
        is the version ranking in :meth:`host_python`.
        """
        names = [*_PREFERRED_HOST_PYTHONS, "python3", "python"]
        if _IS_WINDOWS:
            names.append("py")
        found = [self._runner.which(name) for name in names]
        raw = [path for path in found if path]
        raw.extend(self._glob_python_candidates())

        candidates: list[str] = []
        seen: set[str] = set()
        for path in raw:
            try:
                key = str(Path(path).resolve())
            except OSError:
                key = path
            if key in seen:
                continue
            seen.add(key)
            candidates.append(path)
        return candidates

    @staticmethod
    def _glob_python_candidates() -> list[str]:
        """Glob common off-PATH install locations for python interpreters.

        Returns the (sorted, de-duplicated) matches for the POSIX ``_PYTHON_SEARCH_GLOBS``, or on
        Windows for ``_WINDOWS_PYTHON_SEARCH_GLOBS`` under each environment variable that is set.
        Tests set both to ``()`` to keep discovery hermetic. Final preference among hits is the
        version ranking in :meth:`host_python`, not this order.
        """
        if _IS_WINDOWS:
            patterns = [
                str(Path(os.environ[var]) / pattern)
                for var, pattern in _WINDOWS_PYTHON_SEARCH_GLOBS
                if os.environ.get(var)
            ]
        else:
            patterns = list(_PYTHON_SEARCH_GLOBS)
        matches: list[str] = []
        for pattern in patterns:
            matches.extend(glob.glob(pattern))
        return sorted(set(matches))

    def bootstrap_python(
        self,
        spec: NativeRuntimeSpec,
        feedback: DownloadFeedback | None = None,
    ) -> str:
        """The interpreter ``spec``'s venv is built from: the host's, else the standalone one.

        :meth:`host_python` wins whenever it finds an interpreter inside ``spec``'s bounds.
        Only when it finds none, and this manager was given a :class:`StandalonePython` whose
        version fits the bounds and which has a pinned build for this platform, is that one
        used — downloaded and unpacked first if this is its first use (ADR-051). Called from
        the install path only, so the download happens on the learner's Install click and never
        on a run path (ADR-015).

        Args:
            spec: The runtime whose bounds the interpreter must satisfy.
            feedback: Where the standalone download reports progress and is polled for
                Cancel; inert when omitted.

        Raises:
            ProviderError: No interpreter fits and there is no usable standalone one, the
                standalone download or unpack failed, or the unpacked interpreter does not run.
        """
        host = self.host_python(spec.min_python, spec.max_python)
        if host is not None:
            return host
        standalone = self._standalone
        if (
            standalone is not None
            and standalone.available()
            and _within(standalone.VERSION, spec)
        ):
            path = standalone.ensure(
                feedback if feedback is not None else DownloadFeedback()
            )
            # Probe before trusting it: a Linux whose glibc is older than the build's, or an
            # antivirus that quarantined the binary, fails here with a sentence rather than
            # later inside `python -m venv` with an exit code.
            if self._runner.python_version(path) is None:
                raise ProviderError(
                    Text(
                        "{name}: the standalone Python {version} does not run on this "
                        "computer. Install Python {version} from python.org, then try again.",
                        "{name}: bản Python độc lập {version} không chạy được trên máy tính "
                        "này. Hãy cài Python {version} từ python.org rồi thử lại.",
                    ).format(name=spec.name, version=standalone.FULL_VERSION)
                )
            return path
        maj, minr = spec.min_python
        needs, install = f">= {maj}.{minr}", f"{maj}.{minr}+"
        if spec.max_python is not None:
            top_maj, top_min = spec.max_python
            needs += f" and < {top_maj}.{top_min}"
            install += f" (below {top_maj}.{top_min})"
        raise ProviderError(
            Text(
                "{name}: needs Python {needs}, but no suitable interpreter was found. "
                "Anki's PATH can be minimal — install Python {install} (python.org) or "
                "ensure it's on PATH, then try again.",
                "{name}: cần Python {needs} nhưng không tìm thấy trình thông dịch nào "
                "phù hợp. PATH của Anki có thể rất tối giản — hãy cài Python {install} "
                "(python.org) hoặc đảm bảo nó nằm trong PATH, rồi thử lại.",
            ).format(name=spec.name, needs=needs, install=install)
        )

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

        Console scripts are the reliable cross-platform entry point for these packages
        (``viettts``, ``piper``); on Windows they are ``Scripts/<name>.exe``, else ``bin/<name>``.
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

    def _marker_path(self, spec: NativeRuntimeSpec) -> Path:
        return self.venv_dir(spec) / _INSTALL_MARKER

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
        return self.venv_python(spec).exists() and self._marker_path(spec).exists()

    def ensure_installed(
        self,
        spec: NativeRuntimeSpec,
        on_progress: Callable[[str], None] | None = None,
        *,
        cancelled: Callable[[], bool] | None = None,
    ) -> None:
        """Idempotently create the venv and pip-install ``spec``'s packages.

        No-op if already installed. Otherwise: find the interpreter to build from (the host's,
        else the pinned standalone one — :meth:`bootstrap_python`), create the venv,
        ``pip install`` the declared packages, and write the install marker on success.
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
            if self.is_installed(spec):
                return

            host_python = self.bootstrap_python(
                spec, _ProgressFeedback(on_progress, cancelled)
            )

            venv_dir = self.venv_dir(spec)
            _progress(
                Text(
                    "creating runtime environment at {path}",
                    "đang tạo môi trường runtime tại {path}",
                ).format(path=venv_dir)
            )
            # ``--clear`` rebuilds from scratch: a prior failed install may have left a venv built
            # by a different (e.g. too-old) interpreter, and ``venv`` without it would REUSE that
            # stale interpreter's symlinks (only rewriting pyvenv.cfg) — so pip would still run
            # the old Python and re-hit the version gate. Clearing pins the env to host_python.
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

            venv_python = str(self.venv_python(spec))
            # Best-effort pip upgrade: a fresh venv's pip can be old (e.g. 21.x), which struggles
            # with VCS installs + heavy resolutions; ignore failure (existing pip may suffice).
            _progress(Text("updating pip", "đang cập nhật pip"))
            self._runner.run([venv_python, "-m", "pip", "install", "--upgrade", "pip"])
            _progress(
                Text(
                    "installing {packages} (this may take a while)",
                    "đang cài {packages} (có thể mất một lúc)",
                ).format(packages=", ".join(spec.pip_packages))
            )
            code, output = self._runner.run_capture(
                [venv_python, "-m", "pip", "install", *spec.pip_packages],
                merge_stderr=True,
            )
            if code != 0:
                tail = _tail(output)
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

            marker = self._marker_path(spec)
            marker.parent.mkdir(parents=True, exist_ok=True)
            marker.write_text("ok", encoding="utf-8")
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

    def forget_install(self, spec: NativeRuntimeSpec) -> None:
        """Make ``spec`` read as not installed while keeping its files.

        For a caller that must not delete what the venv holds (data a migration could not put
        back) but needs the next install to run: the marker goes, the venv stays.
        """
        with self._install_lock(spec):
            self._marker_path(spec).unlink(missing_ok=True)

    def require_installed(self, spec: NativeRuntimeSpec) -> None:
        """Raise an actionable error if ``spec`` is not installed (opt-in model, ADR-005).

        The run paths never auto-install: installing is an explicit user toggle (Phase C wires
        it). This keeps the slow, network-heavy first-run install out of the synthesis path.

        Public because a provider needs this check BEFORE it resolves anything expensive —
        piper's voice weights are a 60 MB download, and paying for them to then be told the
        runtime is off is the exact inversion of the sentence above (ADR-015). The run paths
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
        port = port or spec.port or self._free_port()

        # Decide (and, if needed, spawn) under the lock so two concurrent callers can't both
        # spawn: the loser reuses the winner's tracked, still-starting server. The startup poll
        # runs OUTSIDE the lock so a slow start doesn't block shutdown/uninstall of OTHERS.
        with self._servers_lock:
            if self._runner.is_listening(host, port):
                return host, port
            existing = self._servers.get(spec.name)
            if existing is not None and existing.proc.poll() is None:
                # Another caller already started this server; wait for THAT one, don't respawn.
                server = existing
            else:
                self.require_installed(spec)
                # Built-ins last, so an extra can never override one.
                replacements = {
                    f"{{{key}}}": value for key, value in (extra or {}).items()
                }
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
                server = _Server(spec=spec, proc=proc, host=host, port=port)
                self._servers[spec.name] = server
                # No per-launch atexit here: shutdown_all (registered once in __init__) cleans
                # up every tracked server at process exit.

        deadline = time.monotonic() + _SERVER_STARTUP_TIMEOUT
        while time.monotonic() < deadline:
            if self._runner.is_listening(server.host, server.port):
                return server.host, server.port
            if server.proc.poll() is not None:
                raise ProviderError(
                    Text(
                        "{name}: its server exited during startup (check the install / logs).",
                        "{name}: server của nó đã thoát khi đang khởi động (hãy kiểm tra bản "
                        "cài / log).",
                    ).format(name=spec.name)
                )
            time.sleep(_SERVER_POLL_INTERVAL)
        raise ProviderError(
            Text(
                "{name}: its server did not start listening at {host}:{port} within "
                "{seconds}s.",
                "{name}: server của nó không bắt đầu lắng nghe tại {host}:{port} trong vòng "
                "{seconds} giây.",
            ).format(
                name=spec.name,
                host=server.host,
                port=server.port,
                seconds=f"{_SERVER_STARTUP_TIMEOUT:.0f}",
            )
        )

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
        CLIs (e.g. piper) that emit their output bytes on stdout.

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
        with self._servers_lock:
            server = self._servers.pop(spec.name, None)
        # Terminate OUTSIDE the lock: the (bounded) wait must not block a concurrent caller.
        if server is not None:
            self._terminate(server.proc)

    # -- cleanup --------------------------------------------------------------------------
    def shutdown_all(self) -> None:
        """Terminate every sidecar server this manager started (safe from ``atexit``)."""
        with self._servers_lock:
            servers = list(self._servers.values())
            self._servers.clear()
        for server in servers:
            self._terminate(server.proc)

    # -- helpers --------------------------------------------------------------------------
    def _free_port(self) -> int:
        """Pick a free TCP port via the runner if it can, else the stdlib helper."""
        runner_free = getattr(self._runner, "free_port", None)
        if callable(runner_free):
            return int(runner_free())
        return SubprocessRunner.free_port()

    def _terminate(self, proc: Any) -> None:
        runner_terminate = getattr(self._runner, "terminate", None)
        if callable(runner_terminate):
            runner_terminate(proc)
            return
        SubprocessRunner.terminate(proc)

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
    first-touching this at the same moment (a level with two piper/viettts fields) would
    otherwise each construct a manager, and each manager owns its OWN ``_servers`` dict and
    ``_servers_lock`` — the very lock that exists so two callers cannot double-spawn a
    fixed-port sidecar. Split across two managers, ``ensure_running`` on one cannot see the
    other's server: both spawn, the loser fails to bind :8298, and its process is tracked by a
    manager the global no longer points at. Same shape, same reason, as
    ``voice_models.default_voice_store``.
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
