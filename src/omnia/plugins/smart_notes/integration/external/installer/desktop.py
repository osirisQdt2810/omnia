"""The desktop clipper: built from its clone and installed as an app (:class:`DesktopAppInstaller`).

Clone → a build venv from a real host Python (NOT Anki's frozen interpreter) → ``pip install`` its
deps + PyInstaller → ``build.py --no-install`` → install the built app per platform (macOS
``/Applications``, Windows ``%LOCALAPPDATA%\\Programs``, Linux ``~/.local/share``) → open it.
macOS copies with ``ditto`` to keep the code signature that preserves the OS permission grants;
an upgrade over a running app on Windows moves the old copy aside instead of half-deleting it.
"""

from __future__ import annotations

import contextlib
import os
import shutil
from pathlib import Path
from uuid import uuid4

from omnia.core.language.i18n import Text, t
from omnia.plugins.smart_notes.integration.external.installer.commands import (
    CommandRunner,
    InstallError,
    Progress,
)
from omnia.plugins.smart_notes.integration.external.installer.source import (
    ClipperSource,
)
from omnia.plugins.smart_notes.integration.external.integrations import Integration

# PyInstaller's build output name (matches the clipper's build.py APP_NAME). On macOS build.py
# produces ``dist/<name>.app`` (a bundle); on Windows/Linux ``dist/<name>/`` (a onedir folder
# whose binary is ``<name>.exe`` / ``<name>``).
_DESKTOP_APP_NAME = "Omnia Desktop Clipper"
_DESKTOP_APP = f"{_DESKTOP_APP_NAME}.app"

# Marks an install the previous app was still running from. Swept on the next install.
_RETIRED_SUFFIX = ".retired-"

# Retired names are random; a handful of tries is far more than enough to find a free one.
_RETIRE_NAME_ATTEMPTS = 8


class DesktopAppInstaller:
    """Installs, upgrades and opens the desktop clipper app on this platform."""

    def __init__(
        self,
        source: ClipperSource,
        runner: CommandRunner,
        *,
        host_python: str | None,
        platform: str,
        install_root: Path | None = None,
    ) -> None:
        """Args:
        source: The clones directory the app is built from.
        runner: The subprocess seam.
        host_python: A real Python 3.10+ to build the venv from, or ``None`` (an install then
            fails with a clear message).
        platform: ``sys.platform``, or a test's override.
        install_root: Where to install instead of the per-platform default (tests).
        """
        self._source = source
        self._runner = runner
        self._host_python = host_python
        self._platform = platform
        self._install_root = install_root

    def install(self, integration: Integration, progress: Progress) -> None:
        """Clone → build venv → pip → ``build.py --no-install`` → install the app → open it."""
        src = self._source.clone_or_update(integration, progress)
        if not self._host_python:
            raise InstallError(
                Text(
                    "No Python 3.10+ was found to build the app. Install Python (e.g. 3.11 or "
                    "3.12) from python.org, then click Install again.",
                    "Không tìm thấy Python 3.10+ để build ứng dụng. Hãy cài Python (ví dụ 3.11 "
                    "hoặc 3.12) từ python.org, rồi bấm Cài ứng dụng lại.",
                )
            )
        venv = src / ".venv-build"
        venv_py = str(self._venv_python(venv))
        progress(t("Creating the build environment…", "Đang tạo môi trường build…"))
        self._runner.run([self._host_python, "-m", "venv", str(venv)])
        progress(
            t(
                "Installing dependencies (a few hundred MB — first run only)…",
                "Đang cài các gói phụ thuộc (vài trăm MB — chỉ lần đầu)…",
            )
        )
        self._runner.run([venv_py, "-m", "pip", "install", "--upgrade", "pip"])
        self._runner.run(
            [venv_py, "-m", "pip", "install", "-r", "requirements.txt", "pyinstaller"],
            cwd=src,
        )
        progress(
            t(
                "Building the app (this can take several minutes)…",
                "Đang build ứng dụng (có thể mất vài phút)…",
            )
        )
        # --no-install: build.py builds (and on macOS ad-hoc-signs dist/<app> with the STABLE
        # bundle-identifier requirement) but does NOT install — the installer is the single owner
        # of placement, so it knows the exact path to open and controls the copy tool (an earlier
        # bug opened a hardcoded /Applications path the build had never created → nothing launched).
        self._runner.run([venv_py, "build.py", "--no-install"], cwd=src)
        launch_path = self._install_bundle(src, progress)
        progress(
            t(
                "Opening the app — grant the permissions it asks for…",
                "Đang mở ứng dụng — hãy cấp các quyền nó yêu cầu…",
            )
        )
        self._open_desktop_app(launch_path)
        self._source.write_marker(src)

    def _venv_python(self, venv: Path) -> Path:
        if self._platform.startswith("win"):
            return venv / "Scripts" / "python.exe"
        return venv / "bin" / "python"

    def _app_dest_dirs(self) -> list[Path]:
        """The ordered candidate parent directories to install the built app under, per platform.

        macOS tries ``/Applications`` then falls back to ``~/Applications`` (the latter needs no
        admin rights). Windows uses ``%LOCALAPPDATA%\\Programs``; Linux ``~/.local/share`` — both
        per-user, so no elevation is needed. ``install_root`` overrides all of this in tests.
        """
        if self._install_root is not None:
            return [self._install_root]
        home = Path.home()
        if self._platform == "darwin":
            return [Path("/Applications"), home / "Applications"]
        if self._platform.startswith("win"):
            local = os.environ.get("LOCALAPPDATA") or str(home / "AppData" / "Local")
            return [Path(local) / "Programs"]
        return [home / ".local" / "share"]  # linux

    def _install_bundle(self, src: Path, progress: Progress) -> Path:
        """Copy the freshly built app out of the clone's ``dist/`` to a per-platform install
        location and return the path to launch.

        ``build.py --no-install`` leaves the built (and, on macOS, stable-identity-signed) app in
        ``dist/`` (buried in Anki's ``user_files``); the installer owns placing it somewhere
        launchable — and knowing that exact path to open. Tries each candidate dir in order,
        falling back if one isn't writable.
        """
        is_mac = self._platform == "darwin"
        name = _DESKTOP_APP if is_mac else _DESKTOP_APP_NAME
        source = src / "dist" / name
        if not source.exists():
            raise InstallError(
                Text(
                    "The build finished but produced no app at {path}.",
                    "Build xong nhưng không có ứng dụng nào ở {path}.",
                ).format(path=source)
            )
        last_err = ""
        for base in self._app_dest_dirs():
            dest = base / name
            progress(t("Installing into {path}…", "Đang cài vào {path}…", path=base))
            try:
                base.mkdir(parents=True, exist_ok=True)
                self._copy_app(source, dest)
            except (
                OSError,
                shutil.Error,
                InstallError,
            ) as exc:  # not writable → next candidate
                last_err = f"{base}: {exc}"
                continue
            return self._installed_app_path(base)
        raise InstallError(
            Text(
                "Built the app but could not install it. {error}",
                "Đã build ứng dụng nhưng không cài được. {error}",
            ).format(error=last_err)
        )

    def _installed_app_path(self, base: Path) -> Path:
        """Where an app installed under ``base`` is launched from.

        macOS launches the ``.app`` bundle itself; PyInstaller's onedir layout on Windows and
        Linux puts the binary INSIDE a folder of the same name, so the launch path is one level
        deeper. Defined once because the install and the later Open must agree: they disagreed,
        and the Open side looked a directory level too high — on Windows it reported "not
        installed" to a user with a working installation, and on Linux the check passed
        (``exists()`` is true for a directory) and the spawn tried to execute the folder.
        """
        if self._platform == "darwin":
            return base / _DESKTOP_APP
        return base / _DESKTOP_APP_NAME / self._desktop_exe_name()

    def _copy_app(self, source: Path, dest: Path) -> None:
        """Replace ``dest`` with a copy of the built app ``source``.

        macOS uses ``ditto`` (Apple's tool) so the stable code signature ``build.py`` applied to the
        bundle is preserved byte-for-byte — that signature is what keeps the Accessibility / Input
        Monitoring grants across rebuilds. Windows/Linux use :func:`shutil.copytree` (there is no
        ``ditto`` and no signature to preserve; ``symlinks=True`` keeps any onedir symlinks).
        """
        if self._platform == "darwin":
            self._runner.run(
                ["rm", "-rf", str(dest)]
            )  # ditto merges into an existing dir; clear it
            self._runner.run(["ditto", str(source), str(dest)])
        else:
            self._clear_dest(dest)
            shutil.copytree(source, dest, symlinks=True)

    def _clear_dest(self, dest: Path) -> None:
        """Make ``dest`` free for a fresh copy, even while the old app is RUNNING.

        Deleting it outright is what an upgrade used to do, and on Windows that fails: the
        running app holds its own DLLs open, so ``rmtree`` stops at the first one with
        ``[WinError 5] Access is denied`` on something like
        ``_internal/PyQt6/Qt6/bin/MSVCP140.dll`` and the install dies half-done. Telling the
        user to quit first would work, but Upgrade is a button in a settings dialog -- it should
        not require choreography.

        Windows lets a DIRECTORY be renamed while files inside it are open (verified on this
        machine against a live install), so the old app is moved aside rather than deleted.
        Handles already open follow the rename and keep working; a PyInstaller onedir lazy load
        does NOT, because ``sys._MEIPASS`` is the absolute path captured at startup and now
        resolves into the new build sitting at that path. So this buys a mixed-version window
        that ends at the next restart -- which is still strictly better than the half-deleted
        tree the alternative leaves, and unlike that one it fails no worse than a normal
        upgrade would.

        Whether it is running is decided UP FRONT, not by letting the delete fail. ``rmtree``
        deletes everything it walks past before it reaches the locked DLL and gives up, so
        discovering the app is running that way leaves a copy full of holes -- and that hole-y
        copy is precisely what the still-running app would then be left reading from, failing
        at its next lazy load rather than at a moment anyone could connect to the upgrade.
        """
        # Sweep BEFORE retiring anything: afterwards it would delete the copy this very
        # install just moved the running app into. Ahead of the exists() check too, so a
        # reinstall over a vanished app still clears what earlier upgrades left behind.
        self._sweep_retired(dest)
        if not dest.exists():
            return
        if self._app_is_running(dest):
            os.replace(dest, self._retired_path(dest))
            return
        try:
            shutil.rmtree(dest)
        except OSError:
            # Not running, yet something still holds a file -- an indexer or an AV scan. No
            # process is reading this copy, so a partial delete harms nobody; move the remains
            # aside and let the next install sweep them.
            os.replace(dest, self._retired_path(dest))

    def _app_is_running(self, dest: Path) -> bool:
        """Is the installed app holding its own executable open?

        Windows locks the image of a running process, so opening it for writing raises
        ``PermissionError`` -- the same probe that identified this bug against the live install.
        POSIX raises ``ETXTBSY`` instead, but there ``rmtree`` over a running app is legal and
        works, so only the Windows answer needs to change what we do.

        A missing exe means there is nothing to protect, so the caller deletes as before.
        """
        exe = dest / self._desktop_exe_name()
        if not exe.is_file():
            return False
        try:
            with open(exe, "r+b"):
                return False
        except PermissionError:
            return True
        except OSError:
            return False

    @staticmethod
    def _retired_path(dest: Path) -> Path:
        """A retired name nothing on disk is using yet.

        The suffix was ``os.getpid()``, which is ANKI's pid and therefore the SAME for every
        upgrade in one session. ``os.replace`` cannot overwrite a non-empty directory, so a
        second upgrade in one session raised straight back into ``install()``'s ``except
        OSError`` -- read there as "this base is not writable" -- and the user got the same
        "Built the app but could not install it" this whole fix exists to remove.
        """
        for _ in range(_RETIRE_NAME_ATTEMPTS):
            candidate = dest.with_name(f"{dest.name}{_RETIRED_SUFFIX}{uuid4().hex[:8]}")
            if not candidate.exists():
                return candidate
        return dest.with_name(f"{dest.name}{_RETIRED_SUFFIX}{uuid4().hex}")

    @staticmethod
    def _sweep_retired(dest: Path) -> None:
        """Delete copies retired by an earlier upgrade, now that nothing may be holding them.

        Best-effort and silent: one still in use simply waits for the next install. Leaving
        them forever would grow a few hundred MB per upgrade in the user's Programs folder.

        Only ever called BEFORE this install retires a copy of its own, so it can never delete
        the directory the currently-running app was just moved into.
        """
        parent = dest.parent
        if not parent.is_dir():
            return
        for stale in parent.glob(f"{dest.name}{_RETIRED_SUFFIX}*"):
            with contextlib.suppress(OSError):
                shutil.rmtree(stale)

    def _desktop_exe_name(self) -> str:
        return (
            f"{_DESKTOP_APP_NAME}.exe"
            if self._platform.startswith("win")
            else _DESKTOP_APP_NAME
        )

    def _open_desktop_app(self, launch_path: Path) -> None:
        if self._platform == "darwin":
            self._runner.spawn(
                ["open", str(launch_path)]
            )  # open the installed .app bundle
        elif self._platform.startswith("win"):
            self._runner.spawn(["cmd", "/c", "start", "", str(launch_path)])
        else:  # linux: launch the built binary directly
            self._runner.spawn([str(launch_path)])

    def launch(self, integration: Integration) -> str:
        """Launch the installed desktop app, wherever this platform put it."""
        for parent in self._app_dest_dirs():
            launch_path = self._installed_app_path(parent)
            if launch_path.exists():
                self._open_desktop_app(launch_path)
                return t("Opened {path}.", "Đã mở {path}.", path=launch_path)
        looked_in = ", ".join(str(parent) for parent in self._app_dest_dirs())
        raise InstallError(
            Text(
                "{name} is not installed here (looked in {places}). Use Install first.",
                "{name} chưa được cài ở đây (đã tìm trong {places}). Hãy bấm Cài ứng dụng "
                "trước.",
            ).format(name=_DESKTOP_APP_NAME, places=looked_in)
        )
