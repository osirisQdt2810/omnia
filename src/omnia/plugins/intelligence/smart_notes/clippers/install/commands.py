"""The subprocess seam an install runs every command through (:class:`CommandRunner`)."""

from __future__ import annotations

import subprocess
from collections.abc import Callable
from pathlib import Path
from typing import Protocol

from omnia.core.language.i18n import Text

#: Reports one human-readable progress line (shown next to the install button).
Progress = Callable[[str], None]

# A clipboard helper is a convenience; it must never be able to stall an install.
_CLIPBOARD_TIMEOUT_SECONDS = 10


class InstallError(RuntimeError):
    """A step of the install failed (message is safe to show the user)."""


class CommandRunner(Protocol):
    """The subprocess surface the installer needs (injected so tests use a fake)."""

    def run(self, argv: list[str], cwd: Path | None = None) -> None:
        """Run ``argv`` to completion; raise :class:`InstallError` on a non-zero exit."""

    def run_capture(self, argv: list[str], cwd: Path | None = None) -> str:
        """Run ``argv`` and return its stdout; raise :class:`InstallError` on a non-zero exit.

        For short read-only queries (``git rev-parse`` / ``git ls-remote``) whose output the
        installer needs, unlike :meth:`run` which only surfaces output on failure.
        """

    def spawn(self, argv: list[str]) -> None:
        """Fire-and-forget launch (opening an app / a URL / a Finder reveal)."""

    def run_stdin(self, argv: list[str], text: str) -> None:
        """Run ``argv`` feeding ``text`` on stdin (the platform clipboard tools take it there)."""


class SubprocessCommandRunner:
    """The real :class:`CommandRunner`: subprocess with output captured (never Anki's stderr).

    Output is captured to a pipe (writing to Anki's stderr triggers its crash dialog) and the
    tail is surfaced in :class:`InstallError` so a failed clone/pip/build is diagnosable.
    """

    def run(self, argv: list[str], cwd: Path | None = None) -> None:
        try:
            completed = subprocess.run(
                argv,
                cwd=str(cwd) if cwd is not None else None,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                check=False,
                timeout=1800,  # 30-min ceiling; a first-time build + downloads can be slow
            )
        except FileNotFoundError as exc:
            raise InstallError(
                Text(
                    "Command not found: {command}. Is it installed?",
                    "Không tìm thấy lệnh: {command}. Lệnh này đã được cài chưa?",
                ).format(command=repr(argv[0]))
            ) from exc
        except subprocess.TimeoutExpired as exc:
            raise InstallError(
                Text(
                    "`{command} …` timed out.", "`{command} …` quá thời gian chờ."
                ).format(command=argv[0])
            ) from exc
        if completed.returncode != 0:
            tail = (completed.stdout or "").strip()[-1000:]
            raise InstallError(
                Text(
                    "`{command} …` failed (exit {code}).\n{output}",
                    "`{command} …` không thành công (mã thoát {code}).\n{output}",
                ).format(
                    command=" ".join(argv[:3]), code=completed.returncode, output=tail
                )
            )

    def run_capture(self, argv: list[str], cwd: Path | None = None) -> str:
        try:
            completed = subprocess.run(
                argv,
                cwd=str(cwd) if cwd is not None else None,
                capture_output=True,
                text=True,
                check=False,
                timeout=120,  # short read-only git queries
            )
        except FileNotFoundError as exc:
            raise InstallError(
                Text(
                    "Command not found: {command}. Is it installed?",
                    "Không tìm thấy lệnh: {command}. Lệnh này đã được cài chưa?",
                ).format(command=repr(argv[0]))
            ) from exc
        except subprocess.TimeoutExpired as exc:
            raise InstallError(
                Text(
                    "`{command} …` timed out.", "`{command} …` quá thời gian chờ."
                ).format(command=argv[0])
            ) from exc
        if completed.returncode != 0:
            raise InstallError(
                Text(
                    "`{command} …` failed (exit {code}).",
                    "`{command} …` không thành công (mã thoát {code}).",
                ).format(command=" ".join(argv[:3]), code=completed.returncode)
            )
        return completed.stdout or ""

    def spawn(self, argv: list[str]) -> None:
        try:
            subprocess.Popen(argv)  # fixed argv, no shell
        except OSError as exc:
            raise InstallError(
                Text(
                    "Could not launch {command}: {error}",
                    "Không khởi chạy được {command}: {error}",
                ).format(command=repr(argv[0]), error=exc)
            ) from exc

    def run_stdin(self, argv: list[str], text: str) -> None:
        try:
            subprocess.run(
                argv,
                input=text,
                text=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                check=True,
                # A ceiling, like the sibling runners have: xclip normally backgrounds itself,
                # but one that does not would hang the install worker with no limit at all.
                timeout=_CLIPBOARD_TIMEOUT_SECONDS,
            )
        except (OSError, subprocess.SubprocessError) as exc:
            raise InstallError(
                Text(
                    "{command} failed: {error}", "{command} không thành công: {error}"
                ).format(command=repr(argv[0]), error=exc)
            ) from exc
