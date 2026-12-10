"""The process and socket seam every runtime child goes through (:class:`ProcessRunner`).

:class:`SubprocessRunner` is the real one; tests inject a fake, so no venv, pip or network is
ever touched by a unit test.
"""

from __future__ import annotations

import os
import shutil
import socket
import subprocess
import threading
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Any, Protocol, runtime_checkable

from omnia.core.components.logs import get_logger

_logger = get_logger("native_runtime")


# Suppress the flashing console window a child process pops on Windows (pip/venv/piper). The
# flag only exists on Windows, so ``getattr`` defaults it to 0 (a no-op) on macOS/Linux.
_NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def output_tail(output: bytes, max_chars: int = 1200) -> str:
    """Decode the last chunk of captured child output, for surfacing in an error message.

    pip's failure reason (e.g. "Could not find a version that satisfies torch") is in the last
    lines, so we keep the tail (trimmed to ``max_chars``) rather than the whole, often-huge log.
    """
    text = output.decode("utf-8", "replace").strip()
    return ("…" + text[-max_chars:]) if len(text) > max_chars else text


# How often a cancellable tool run asks whether the learner gave up. A child that prints nothing
# for minutes (pip resolving, a silent download) is still ended within this long of the click.
_CANCEL_POLL_SECONDS = 0.25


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


def child_env() -> dict[str, str]:
    """The environment every child of Omnia's gets: ours, minus :data:`_STRIPPED_CHILD_ENV`.

    For any child that runs a Python other than Anki's own (a runtime's venv, a host
    interpreter, pip, a build), so it never reads Anki's stdlib or packages instead of its own.
    """
    return {k: v for k, v in os.environ.items() if k not in _STRIPPED_CHILD_ENV}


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
        # (see core/components/logs docstring); progress is surfaced via on_progress, not the pipes.
        completed = subprocess.run(
            list(argv),
            input=input,
            timeout=timeout,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            creationflags=_NO_WINDOW,
            env=child_env(),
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
            env=child_env(),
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
                env=child_env(),
            )
        # The child gets its own copy of the descriptor; ours closes as soon as it is spawned.
        with log.open("ab") as sink:
            return subprocess.Popen(
                list(argv),
                stdin=subprocess.PIPE,
                stdout=sink,
                stderr=subprocess.STDOUT,
                creationflags=_NO_WINDOW,
                env=child_env(),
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
        env = child_env()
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
