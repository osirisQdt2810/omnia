"""The subprocess seam an install runs every command through (:class:`CommandRunner`).

A command run from inside Anki does not see the environment a terminal does. Anki started from
the Dock or Finder has the system's minimal ``PATH`` (no Homebrew, no MacPorts), and Anki's
launcher may set interpreter variables for its own Python. So :class:`SubprocessCommandRunner`
gives each command an environment of its own (:meth:`~SubprocessCommandRunner.environment`):
Anki's, minus the interpreter variables a host Python must not read, with the usual tool folders
added to ``PATH`` and git told never to wait for a password. It resolves each tool to its full
path first, so a missing one is said by name ("needs git") instead of failing somewhere deep
in a step, and every failure carries the whole command and the end of what it printed.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Optional, Protocol

from omnia.core.language.i18n import Text
from omnia.core.system.native_runtimes.venvs import child_env

#: Reports one human-readable progress line (shown next to the install button).
Progress = Callable[[str], None]

# A clipboard helper is a convenience; it must never be able to stall an install.
_CLIPBOARD_TIMEOUT_SECONDS = 10

#: The end of a failed command's output kept in its error: the reason is in the last lines.
_OUTPUT_TAIL = 1000
#: How much of a failed command's own words its error repeats.
_COMMAND_CHARS = 300

#: Where tools live that a GUI app's minimal ``PATH`` leaves out, per platform: Homebrew (Apple
#: silicon, then Intel), MacPorts; on Linux, the local prefix. Windows apps get the user's
#: ``PATH`` as it is.
_TOOL_DIRS: Mapping[str, tuple[str, ...]] = {
    "darwin": ("/opt/homebrew/bin", "/usr/local/bin", "/opt/local/bin"),
    "linux": ("/usr/local/bin",),
}

#: Where to get a tool a command needs, said with "needs <tool>".
_WHERE_TO_GET = {"git": "https://git-scm.com/downloads"}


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

    Args:
        platform: ``sys.platform``, or a test's; decides the tool folders added to ``PATH``.
        environ: The environment commands start from; Omnia's child environment by default
            (:func:`~omnia.core.system.native_runtimes.venvs.child_env`).
        which: Finds a tool on a ``PATH`` (``shutil.which``; a test's stand-in).
    """

    def __init__(
        self,
        *,
        platform: Optional[str] = None,
        environ: Optional[Mapping[str, str]] = None,
        which: Callable[..., Optional[str]] = shutil.which,
    ) -> None:
        self._platform = platform if platform is not None else sys.platform
        self._environ = dict(environ) if environ is not None else child_env()
        self._which = which

    def environment(self) -> dict[str, str]:
        """The environment every command runs in (see the module docstring)."""
        env = dict(self._environ)
        known = [p for p in env.get("PATH", "").split(os.pathsep) if p]
        extra = [
            d
            for d in _TOOL_DIRS.get(self._platform, ())
            if d not in known and Path(d).is_dir()
        ]
        env["PATH"] = os.pathsep.join([*known, *extra])
        # A clone over https never asks for a password here: with no terminal to type it in,
        # git would wait for one until the step's timeout.
        env["GIT_TERMINAL_PROMPT"] = "0"
        return env

    def resolve(self, argv: list[str], env: Mapping[str, str]) -> list[str]:
        """``argv`` with its tool's full path, found on ``env``'s ``PATH``.

        A tool named by a path (a venv's Python) is left as it is.

        Raises:
            InstallError: The tool is on no folder of the ``PATH``: what is needed, by name.
        """
        tool = argv[0]
        if os.sep in tool or (os.altsep and os.altsep in tool):
            return argv
        found = self._which(tool, path=env.get("PATH", ""))
        if found:
            return [found, *argv[1:]]
        where = _WHERE_TO_GET.get(tool)
        if where:
            raise InstallError(
                Text(
                    "This step needs {tool}, which was not found on this computer. Install "
                    "it from {where}, restart Anki, then try again.",
                    "Bước này cần {tool}, nhưng không tìm thấy trên máy này. Hãy cài nó từ "
                    "{where}, khởi động lại Anki, rồi thử lại.",
                ).format(tool=tool, where=where)
            )
        raise InstallError(
            Text(
                "This step needs {tool}, which was not found on this computer. Install it, "
                "restart Anki, then try again.",
                "Bước này cần {tool}, nhưng không tìm thấy trên máy này. Hãy cài nó, khởi "
                "động lại Anki, rồi thử lại.",
            ).format(tool=tool)
        )

    def run(self, argv: list[str], cwd: Path | None = None) -> None:
        env = self.environment()
        command = self.resolve(argv, env)
        try:
            completed = subprocess.run(
                command,
                cwd=str(cwd) if cwd is not None else None,
                env=env,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                encoding="utf-8",
                errors="replace",
                check=False,
                timeout=1800,  # 30-min ceiling; a first-time build + downloads can be slow
            )
        except (OSError, subprocess.SubprocessError) as exc:
            raise self._not_run(argv, exc) from exc
        if completed.returncode != 0:
            raise self._failed(argv, completed.returncode, completed.stdout)

    def run_capture(self, argv: list[str], cwd: Path | None = None) -> str:
        env = self.environment()
        command = self.resolve(argv, env)
        try:
            completed = subprocess.run(
                command,
                cwd=str(cwd) if cwd is not None else None,
                env=env,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                check=False,
                timeout=120,  # short read-only git queries
            )
        except (OSError, subprocess.SubprocessError) as exc:
            raise self._not_run(argv, exc) from exc
        if completed.returncode != 0:
            raise self._failed(argv, completed.returncode, completed.stderr)
        return completed.stdout or ""

    def spawn(self, argv: list[str]) -> None:
        env = self.environment()
        command = self.resolve(argv, env)
        try:
            subprocess.Popen(command, env=env)  # fixed argv, no shell
        except OSError as exc:
            raise InstallError(
                Text(
                    "Could not launch {command}: {error}",
                    "Không khởi chạy được {command}: {error}",
                ).format(command=repr(argv[0]), error=exc)
            ) from exc

    def run_stdin(self, argv: list[str], text: str) -> None:
        env = self.environment()
        command = self.resolve(argv, env)
        try:
            subprocess.run(
                command,
                input=text,
                env=env,
                text=True,
                encoding="utf-8",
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

    @staticmethod
    def _shown(argv: list[str]) -> str:
        """The command as its error repeats it: every word, cut short when it is long."""
        words = " ".join(argv)
        return words if len(words) <= _COMMAND_CHARS else words[:_COMMAND_CHARS] + "…"

    @classmethod
    def _not_run(cls, argv: list[str], exc: BaseException) -> InstallError:
        """The command could not run at all, or ran out of time."""
        if isinstance(exc, subprocess.TimeoutExpired):
            return InstallError(
                Text("`{command}` timed out.", "`{command}` quá thời gian chờ.").format(
                    command=cls._shown(argv)
                )
            )
        return InstallError(
            Text(
                "`{command}` could not run: {error}",
                "`{command}` không chạy được: {error}",
            ).format(command=cls._shown(argv), error=exc)
        )

    @classmethod
    def _failed(cls, argv: list[str], code: int, output: Optional[str]) -> InstallError:
        """The command ran and failed: the whole command, its exit code, and its last words."""
        tail = (output or "").strip()[-_OUTPUT_TAIL:]
        return InstallError(
            Text(
                "`{command}` failed (exit {code}).\n{output}",
                "`{command}` không thành công (mã thoát {code}).\n{output}",
            ).format(command=cls._shown(argv), code=code, output=tail)
        )
