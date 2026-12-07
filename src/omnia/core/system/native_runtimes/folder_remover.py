"""Deleting a runtime's folder while the processes that ran from it are still ending.

On Windows a file a process has open or mapped (its ``.exe``, a DLL, a ``.pyd``, a model it
memory-maps) cannot be deleted, and a runtime's processes do not end the moment its stop
returns: the stop waits for the process the manager started, which on Windows is the venv's
``Scripts\\python.exe`` launcher. The real interpreter it started, and the engines THAT one
started (omnia-infer's ``llama-server``), end a moment later, asynchronously, as their job
objects close. A delete made right after the stop found their files still locked; the errors
were swallowed, 28.5 MB of llama.cpp stayed behind, and the row said "not installed".

:class:`FolderRemover` therefore retries on Windows, with a short backoff and a bound, and when
something is still there at the end it logs exactly what and hands the list back, so the caller
can say so instead of reporting a clean removal. Elsewhere one attempt is the whole story: a
POSIX process holds no lock on a file it has open, and a failure there (permissions) is not one
that waiting fixes.
"""

from __future__ import annotations

import os
import shutil
import time
from collections.abc import Callable
from pathlib import Path

from omnia.core.components.logs import get_logger
from omnia.core.language.i18n import Text

_logger = get_logger("native_runtime")

#: Read when a remover is built, not inline, so tests can exercise both platforms on one host.
_IS_WINDOWS = os.name == "nt"

#: How long a Windows delete keeps retrying. A process killed through its job object is gone
#: in well under a second; this covers a busy machine, and bounds the wait of a UI that asked.
WINDOWS_PATIENCE_SECONDS = 10.0
#: The first pause between attempts, doubled after each one up to the cap.
_FIRST_DELAY_SECONDS = 0.1
_MAX_DELAY_SECONDS = 1.0
#: How many of the files left behind the log names (the count is always logged).
_LOGGED_PATHS = 10

#: What a runtime row says when an uninstall had to leave something behind. ``{what}`` is one
#: of the counts below: :meth:`FolderRemover.remove` hands back files, or folders when no file
#: is left, so the notice names whichever it got.
_LEFT_BEHIND = Text(
    "Uninstalled, but {what} in {folder} could not be deleted: still in use. "
    "Installing again removes what is left, or delete that folder after closing Anki.",
    "Đã gỡ, nhưng không xóa được {what} trong {folder} vì vẫn đang được dùng. "
    "Cài lại sẽ xóa phần còn lại, hoặc hãy xóa thư mục đó sau khi đóng Anki.",
)
_ONE_FILE = Text("1 file", "1 tệp")
_FILES = Text("{count} files", "{count} tệp")
_ONE_FOLDER = Text("1 folder", "1 thư mục")
_FOLDERS = Text("{count} folders", "{count} thư mục")


class FolderRemover:
    """Deletes a folder, waiting out files that processes which are ending still hold."""

    def __init__(
        self,
        *,
        patience: float | None = None,
        clock: Callable[[], float] = time.monotonic,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        """Initialise the remover.

        Args:
            patience: Seconds to keep retrying a delete that left files behind. None means
                :data:`WINDOWS_PATIENCE_SECONDS` on Windows and 0 (one attempt) elsewhere.
            clock, sleep: The time seam, replaced in tests.
        """
        if patience is None:
            patience = WINDOWS_PATIENCE_SECONDS if _IS_WINDOWS else 0.0
        self._patience = patience
        self._clock = clock
        self._sleep = sleep

    def remove(self, folder: Path) -> list[Path]:
        """Delete ``folder`` and everything in it; a folder already gone is a success.

        Returns:
            What is still there once the patience is used up: the files (or, with no file
            left, the folders) that could not be deleted. Empty when ``folder`` is gone. A
            non-empty result is logged here, so a caller that has nowhere to show it loses
            nothing by ignoring it.
        """
        deadline = self._clock() + self._patience
        delay = _FIRST_DELAY_SECONDS
        while True:
            shutil.rmtree(folder, ignore_errors=True)
            if not folder.exists():
                return []
            if self._clock() >= deadline:
                break
            self._sleep(delay)
            delay = min(delay * 2, _MAX_DELAY_SECONDS)
        left = self._left_in(folder)
        _logger.warning(
            "could not delete %s after %.0fs: %d item(s) still in use: %s",
            folder,
            self._patience,
            len(left),
            ", ".join(str(path) for path in left[:_LOGGED_PATHS])
            + (" …" if len(left) > _LOGGED_PATHS else ""),
        )
        return left

    @staticmethod
    def notice(left: list[Path], folder: Path) -> Text:
        """The row's notice for what :meth:`remove` left in ``folder``.

        Args:
            left: The paths :meth:`remove` returned; not empty.
            folder: The folder that was being deleted, named in the notice.

        Returns:
            "Uninstalled, but 2 files in … could not be deleted …", counting folders instead
            when every path left is a folder.
        """
        count = len(left)
        if all(path.is_dir() for path in left):
            what = _ONE_FOLDER if count == 1 else _FOLDERS.format(count=count)
        else:
            what = _ONE_FILE if count == 1 else _FILES.format(count=count)
        return _LEFT_BEHIND.format(what=what, folder=folder)

    @staticmethod
    def _left_in(folder: Path) -> list[Path]:
        """The files left under ``folder``; with none, its folders (or ``folder`` itself)."""
        entries = sorted(folder.rglob("*"))
        files = [path for path in entries if not path.is_dir()]
        return files or entries or [folder]
