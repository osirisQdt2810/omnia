"""The files a runtime's venv keeps about itself: its install marker and its server's log.

:class:`InstallMarker` is the file a venv gets once its ``pip install`` fully succeeded. Its
presence (with the venv's python) is what makes a runtime installed, so an install killed mid-pip
is redone. It names what was installed (the runtime's pinned packages, the version in them), so a
runtime this Omnia pins differently reads as needing an update rather than as current. An older
marker says only ``ok``: installed, and never current.

:class:`RuntimeLog` is a native runtime's log file, kept per start and read back as a short tail
with secrets masked. A server a runtime runs (ADR-005) used to send its output nowhere, so a
server that died during startup left the learner with "check the logs" and no log. A spec that
names a ``log_name`` now gets its server's stdout and stderr written to
``<venv>/logs/<log_name>``; inside the venv so uninstalling removes it with everything else.
:meth:`RuntimeLog.rotate` runs before each start and keeps the previous run as
``<log_name>.1``, so the run that crashed is still readable after the learner presses Restart,
and the file never grows without bound. :meth:`RuntimeLog.tail` is what a "Show log" button
reads: the last lines only, with every secret it is given (an API key the server was started
with) replaced before the text leaves this class.

Pure stdlib, no ``aqt``/``anki``.
"""

from __future__ import annotations

import os
from collections.abc import Sequence
from pathlib import Path

from omnia.core.components.logs import get_logger

_logger = get_logger("runtime_log")

# What a masked secret reads as. Fixed width, so the tail says nothing about the key's length.
MASK = "••••••••"

# How much of the end of the file a tail reads. A server can log megabytes; a "Show log" panel
# needs the last screenful, and reading only the end keeps that cheap however big the file is.
_TAIL_BYTES = 64 * 1024


class RuntimeLog:
    """The log file of one runtime's server."""

    def __init__(self, path: Path) -> None:
        self._path = path

    @property
    def path(self) -> Path:
        """Where the current run writes."""
        return self._path

    def rotate(self) -> None:
        """Keep the previous run as ``<name>.1`` and make room for a fresh one.

        Best-effort: on Windows a file another process still holds open (an orphaned server
        from a crashed Anki) cannot be renamed; the new run then appends to it instead of
        failing to start over a log.
        """
        self._path.parent.mkdir(parents=True, exist_ok=True)
        if not self._path.exists():
            return
        try:
            os.replace(self._path, self._path.with_name(self._path.name + ".1"))
        except OSError:
            _logger.debug("could not rotate %s; appending", self._path, exc_info=True)

    def tail(self, max_lines: int = 200, *, secrets: Sequence[str] = ()) -> str:
        """The last ``max_lines`` lines of the current run, each secret replaced by :data:`MASK`.

        Args:
            max_lines: How many lines to return at most.
            secrets: Values that must never be shown (empty strings are ignored).

        Returns:
            The text, or ``""`` when the runtime has not written a log yet.
        """
        try:
            with self._path.open("rb") as handle:
                size = handle.seek(0, os.SEEK_END)
                handle.seek(max(0, size - _TAIL_BYTES))
                data = handle.read()
        except FileNotFoundError:
            return ""
        text = data.decode("utf-8", "replace")
        # Longest first, so a secret that contains another is masked whole.
        for secret in sorted((s for s in secrets if s), key=len, reverse=True):
            text = text.replace(secret, MASK)
        lines = text.splitlines()
        if size > _TAIL_BYTES and lines:
            lines = lines[1:]  # the first line was cut mid-way by the byte window
        return "\n".join(lines[-max_lines:])


class InstallMarker:
    """The marker of one venv."""

    NAME = ".omnia-installed"

    def __init__(self, venv_dir: Path) -> None:
        self.path = venv_dir / self.NAME

    def present(self) -> bool:
        return self.path.exists()

    def matches(self, packages: Sequence[str]) -> bool:
        """Whether the venv holds exactly ``packages`` (the pins it was installed with)."""
        try:
            return self.path.read_text(encoding="utf-8") == self.stamp(packages)
        except OSError:
            return False

    def write(self, packages: Sequence[str]) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(self.stamp(packages), encoding="utf-8")

    @staticmethod
    def stamp(packages: Sequence[str]) -> str:
        return "\n".join(packages)
