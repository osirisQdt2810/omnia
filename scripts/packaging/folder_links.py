"""Linking a folder into another, live where the OS allows it (:class:`FolderLinks`).

Where the OS refuses a symlink — Windows without Developer Mode or an elevated shell — each item
falls back on its own: a directory becomes a **junction** (no privilege needed, and just as live
as a symlink) and a file is **copied**.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Optional


class FolderLinks:
    """Symlinks and junctions: made, recognised and removed without following them."""

    @staticmethod
    def is_link(path: Path) -> bool:
        """True if ``path`` is a symlink OR a Windows junction — both are unlinked, not walked.

        ``Path.is_symlink()`` alone is not enough: a junction is a reparse point CPython reports as
        ``is_symlink() == False`` and ``is_dir() == True``, so the clear-out below would take it for
        a real directory and hand it to :func:`shutil.rmtree` — which refuses ("Cannot call rmtree
        on a symbolic link") and aborts the run. The install would then be a one-shot: fine the
        first time, broken on every re-run. ``os.readlink`` succeeds on a junction (3.8+), which is
        the portable way to ask.
        """
        if path.is_symlink():
            return True
        try:
            os.readlink(path)
        except OSError:
            return False
        return True

    @staticmethod
    def remove(path: Path) -> None:
        """Remove a link entry without following it, leaving its target untouched.

        Try, don't predict. Every way of asking "is this a directory link?" up front is wrong for
        some case: ``Path.is_dir()`` FOLLOWS the link, so a POSIX symlink-to-a-directory looks like
        a directory (``os.rmdir`` then refuses it with ``ENOTDIR``, breaking every re-install on the
        platform the dev loop runs on), and a DANGLING Windows directory symlink looks like a file
        (``unlink`` then refuses it, because Windows needs ``rmdir`` for one).

        Attempting ``rmdir`` first covers every directory link — Windows junction, Windows directory
        symlink, live or dangling — and the failure it raises for a file link, or for any symlink on
        POSIX, is exactly the signal to unlink instead. ``rmdir`` never removes the target: POSIX
        requires it to fail with ``ENOTDIR`` when the path names a symlink.
        """
        try:
            os.rmdir(path)
        except OSError:
            path.unlink()

    @staticmethod
    def create_junction(src: Path, dest: Path) -> None:
        """Create a Windows directory junction ``dest`` -> ``src`` (needs no special privilege)."""
        try:
            import _winapi

            _winapi.CreateJunction(str(src), str(dest))
        except (ImportError, AttributeError, OSError):
            # Fall back to the shell built-in, which does the same thing.
            try:
                subprocess.run(
                    ["cmd", "/c", "mklink", "/J", str(dest), str(src)],
                    check=True,
                    capture_output=True,
                    text=True,
                )
            except subprocess.CalledProcessError as exc:
                # capture_output hides the ONE line that says why — and junctions genuinely are
                # unsupported in places (a UNC path, a non-NTFS volume). Without this the install
                # fails as a bare "returned non-zero exit status 1".
                raise SystemExit(
                    f"Could not create a junction {dest} -> {src}:\n"
                    f"  {(exc.stderr or exc.stdout or '').strip() or 'mklink gave no reason'}\n"
                    "Junctions need NTFS and a local path; re-run with --copy to install a snapshot."
                ) from exc

    @staticmethod
    def place(src: Path, dest: Path, *, copy: bool) -> Optional[str]:
        """Symlink (or copy) ``src`` to ``dest``; return a note if it had to fall back.

        On Windows, creating a symlink needs either Developer Mode or an elevated shell; without
        one, ``os.symlink`` raises ``OSError`` (WinError 1314) and the whole install used to abort.
        It falls back instead — a **junction** for a directory (no privilege required, and still a
        live view of the repo, so ``core``/``gui``/``plugins`` edits are picked up exactly as a
        symlink would) and a **copy** for the handful of top-level files (junctions are
        directory-only). Copied files are re-copied on every run, so a re-run after editing one is
        all that is needed.

        The note is RETURNED rather than accumulated in a module global: ``AddonInstaller.install`` is
        importable and gets called more than once per process (``sync_to_anki`` is one caller), and a global
        that a raising ``install`` never clears would report the previous run's fallbacks as this
        run's.

        Args:
            src: The source file or directory.
            dest: The destination path to create.
            copy: Copy instead of symlinking.

        Returns:
            A one-line description of the fallback used, or None when the symlink (or the
            requested copy) succeeded outright.
        """
        if copy:
            if src.is_dir():
                shutil.copytree(src, dest)
            else:
                shutil.copy2(src, dest)
            return None
        try:
            dest.symlink_to(src, target_is_directory=src.is_dir())
        except FileExistsError:
            # NOT a missing privilege: the caller failed to clear a prior assembly. Falling back
            # here would hide that behind a junction attempt and a CalledProcessError from cmd.
            raise
        except OSError:
            if not sys.platform.startswith("win"):
                raise
            if src.is_dir():
                FolderLinks.create_junction(src, dest)
                return f"{dest.name}/ -> junction (live, same as a symlink)"
            shutil.copy2(src, dest)
            return f"{dest.name} -> copied (re-run this script after editing it)"
        return None
