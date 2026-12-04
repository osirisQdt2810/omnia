"""One-click installer for the companion clippers, driven from the Integrations tab.

Two install kinds (see
:class:`~omnia.plugins.smart_notes.integration.external.integrations.Integration`):

* ``"desktop"`` — clone the repo → create a build venv from a real host Python (NOT Anki's frozen
  interpreter) → ``pip install`` its deps + PyInstaller → run ``build.py --no-install`` (which builds
  into ``dist/`` and, on macOS, ad-hoc-signs the bundle with the STABLE bundle-identifier
  requirement, but does NOT install) → install the built app into a per-platform location (macOS
  ``/Applications``, Windows ``%LOCALAPPDATA%\\Programs``, Linux ``~/.local/share``) → open it (which
  then prompts for the OS permissions). Replaces the whole manual "make a venv, pip install, python
  build.py, install, open, grant" flow with one click. It is a genuinely long job (hundreds of MB + a
  PyInstaller freeze), so callers run :meth:`install` OFF the Qt main thread and surface ``progress``.
* ``"web"`` — a browser extension can't be installed programmatically (Chrome blocks it), so this
  clones the repo, puts the folder on the clipboard, and opens a local finish-install page in the
  Chrome profile the user actually uses. Chrome will not open ``chrome://extensions`` from the
  command line either (it drops the URL), which is why that page exists.

Everything is cross-platform (macOS / Windows / Linux): git + venv + pip + build.py are the same
everywhere, and the venv python and install location branch on ``platform``. The installer is the
single owner of installation (``build.py`` is run with ``--no-install``) so it controls both the
location it opens and the copy tool: macOS copies with ``ditto`` to preserve the code signature
``build.py`` applied (that signature is what keeps Accessibility / Input-Monitoring grants across
rebuilds); Windows/Linux copy with :func:`shutil.copytree`. Reinstalling later pulls + rebuilds;
:meth:`status` compares the installed commit (recorded in an ``.omnia-installed`` marker) against
the remote ``main`` HEAD so the button can offer Install / Upgrade / Up-to-date.

The orchestration is pure of Anki/Qt and takes an injected :class:`CommandRunner` + host-python +
clones dir (and an optional ``install_root``), so it unit-tests with a fake runner (no real
git/pip/network) and installs under a temp dir instead of the real ``/Applications``.
"""

from __future__ import annotations

import contextlib
import os
import shutil
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path
from typing import TYPE_CHECKING, Optional, Protocol
from urllib.parse import quote
from uuid import uuid4

if TYPE_CHECKING:
    from omnia.plugins.smart_notes.integration.external.browser import ChromeProfile

from omnia.core.i18n import Text, t
from omnia.core.logging import get_logger

from .integrations import Integration

Progress = Callable[[str], None]

# PyInstaller's build output name (matches the clipper's build.py APP_NAME). On macOS build.py
# produces ``dist/<name>.app`` (a bundle); on Windows/Linux ``dist/<name>/`` (a onedir folder
# whose binary is ``<name>.exe`` / ``<name>``).
_DESKTOP_APP_NAME = "Omnia Desktop Clipper"
_DESKTOP_APP = f"{_DESKTOP_APP_NAME}.app"
# The extension page Reload opens. It carries ?omnia-reload=1, which the clipper answers by
# reloading itself and reopening Settings (see that repo's options.js / background.js).
_WEB_OPTIONS_PAGE = "src/options.html"
# Marks an install the previous app was still running from. Swept on the next install.
_RETIRED_SUFFIX = ".retired-"

# Retired names are random; a handful of tries is far more than enough to find a free one.
_RETIRE_NAME_ATTEMPTS = 8
# Marker file written into a clone after a successful install, holding the installed commit SHA.
# status() compares it against the remote main HEAD to offer Install / Upgrade / Up-to-date
# (mirrors the ``.omnia-installed`` marker the native-runtime manager uses for its venvs).
_MARKER = ".omnia-installed"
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


class ClipperInstaller:
    """Clones + builds + installs (desktop) or reveals (web) a clipper integration."""

    def __init__(
        self,
        *,
        clones_dir: Path,
        host_python: str | None,
        runner: CommandRunner,
        platform: str | None = None,
        install_root: Path | None = None,
        token_provider: Callable[[], str] | None = None,
    ) -> None:
        """Initialise the installer.

        Args:
            clones_dir: Directory to clone the clipper repos into (e.g. ``user_files/clippers``).
            host_python: Path to a real Python 3.10+ to build the venv from, or ``None`` if none
                was found (a desktop install then fails with a clear message).
            runner: The subprocess runner (injected; a fake in tests).
            platform: ``sys.platform`` override (for tests). Defaults to the running platform.
            install_root: Override the directory the built app is installed under (for tests, so
                they never touch the real ``/Applications``). ``None`` uses the per-platform
                default(s) — see :meth:`_app_dest_dirs`.
            token_provider: Returns the loopback token the web clipper needs to ask Omnia to
                regenerate a note, handed over in the Reload URL because a browser extension
                cannot read the file the desktop clipper takes it from. Injected rather than
                looked up here: the token belongs to another plugin, and only the dialog layer
                is allowed to know both. ``None`` (or a blank result) simply omits it, and the
                extension keeps whatever token it already had.
        """
        self._clones_dir = clones_dir
        self._host_python = host_python
        self._runner = runner
        self._platform = platform if platform is not None else sys.platform
        self._install_root = install_root
        self._token_provider = token_provider or (lambda: "")

    def install(self, integration: Integration, progress: Progress) -> None:
        """Install ``integration`` per its ``install_kind`` (progress reported via ``progress``)."""
        if not integration.repo_url or not integration.install_kind:
            raise InstallError(
                Text(
                    "{name} can't be installed automatically.",
                    "Không cài tự động được {name}.",
                ).format(name=integration.name)
            )
        if integration.install_kind == "desktop":
            self._install_desktop(integration, progress)
        elif integration.install_kind == "web":
            self._reveal_web(integration, progress)
        else:
            raise InstallError(
                Text(
                    "Unknown install kind {kind}.", "Không rõ kiểu cài {kind}."
                ).format(kind=repr(integration.install_kind))
            )

    # -- desktop: clone -> venv -> pip -> build -> open ----------------------------------------

    def _install_desktop(self, integration: Integration, progress: Progress) -> None:
        src = self._clone_or_update(integration, progress)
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
        self._write_marker(src)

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

    # -- web: clone -> clipboard + open the finish-install page --------------------------------

    def _reveal_web(self, integration: Integration, progress: Progress) -> None:
        """Take the user as far as Chrome allows, and say where the last step is.

        Chrome has closed every route to installing an unpacked extension programmatically —
        measured on Chrome 151/152, not assumed: ``--load-extension`` is ignored, and while the
        DevTools ``Extensions.loadUnpacked`` command does load one, it is SESSION-ONLY (nothing
        is recorded in the profile, so it is gone at the next restart). A CRX outside the Web
        Store is refused. So the final click is the user's, and the job here is to leave them
        one paste away from it rather than in a file manager wondering what to do.

        It cannot even open ``chrome://extensions`` for them: Chrome drops a ``chrome://`` URL
        given on the command line and opens the new-tab page instead (see
        :mod:`~omnia.plugins.smart_notes.integration.external.install_page`). So what gets
        opened, in the right profile, is a local page carrying the folder, the address, and the
        steps.
        """
        src = self._clone_or_update(integration, progress)
        self._copy_to_clipboard(str(src))
        profile = self._chrome_profile()
        page = self._write_install_page(integration, src, profile)
        progress(
            t(
                "Opening the finish-install page in your '{profile}' profile. Go to "
                "chrome://extensions, turn on Developer mode, click 'Load unpacked', and paste "
                "the path (already copied): {path}",
                "Đang mở trang hoàn tất cài đặt trong profile '{profile}' của bạn. Vào "
                "chrome://extensions, bật Developer mode, bấm 'Load unpacked', rồi dán đường "
                "dẫn (đã được sao chép): {path}",
                profile=profile.name,
                path=src,
            )
            if profile
            else t(
                "Opening the finish-install page. Go to chrome://extensions, turn on "
                "Developer mode, click 'Load unpacked', and paste the path (already copied): "
                "{path}",
                "Đang mở trang hoàn tất cài đặt. Vào chrome://extensions, bật Developer mode, "
                "bấm 'Load unpacked', rồi dán đường dẫn (đã được sao chép): {path}",
                path=src,
            )
        )
        self._open_chrome(page.as_uri() if page else None, profile)
        self._write_marker(src)

    def _write_install_page(
        self,
        integration: Integration,
        source: Path,
        profile: Optional[ChromeProfile],
    ) -> Optional[Path]:
        """Write the finish-install page next to the clone; None when it cannot be written.

        Beside the clone rather than inside it: the folder is about to be handed to "Load
        unpacked", and an extension directory should contain the extension and nothing else.
        """
        from omnia.plugins.smart_notes.integration.external.install_page import (
            render_install_page,
        )

        path = self._install_page_path(integration)
        try:
            path.write_text(
                render_install_page(source, profile.name if profile else ""),
                encoding="utf-8",
            )
        except (
            OSError
        ):  # a page we cannot write must not fail an install that succeeded
            return None
        return path

    def _install_page_path(self, integration: Integration) -> Path:
        """Where an install writes (and a later Reload looks for) the finish-install page.

        One definition because two features depend on the same file: the install opens it, and
        a Reload that finds nothing loaded points the user back at it.
        """
        return self._clones_dir / f"{integration.key}-finish-install.html"

    def _chrome_profile(self) -> Optional[ChromeProfile]:
        """The Chrome profile to INSTALL into, or None when it cannot be determined.

        Deliberately still the last-used one: an install has to choose a single profile, and
        the one Chrome is sitting in is the only defensible choice. Finding an EXISTING
        install is the opposite problem — see :meth:`_chrome_profiles`.
        """
        return next(iter(self._chrome_profiles()), None)

    def _chrome_profiles(self) -> list[ChromeProfile]:
        """Every Chrome profile, preferred first — the profiles a lookup must search."""
        from omnia.plugins.smart_notes.integration.external.browser import (
            chrome_profiles,
        )

        try:
            return chrome_profiles(self._platform)
        except Exception:  # reading Chrome's files is best-effort, never a crash
            return []

    def _copy_to_clipboard(self, text: str) -> None:
        """Put ``text`` on the clipboard so 'Load unpacked' is a paste, not a hunt.

        Best-effort and silent on failure: a missing clipboard tool must not fail an install
        whose real output is the cloned folder.
        """
        try:
            if self._platform == "darwin":
                self._runner.run_stdin(["pbcopy"], text)
            elif self._platform.startswith("win"):
                self._runner.run_stdin(["clip"], text)
            else:
                self._runner.run_stdin(["xclip", "-selection", "clipboard"], text)
        except Exception:
            pass

    def _open_chrome(
        self,
        url: Optional[str],
        profile: Optional[ChromeProfile] = None,
        *,
        executable: Optional[str] = None,
    ) -> None:
        """Open ``url`` in Chrome — in ``profile`` when one could be identified.

        Chrome numbers profile directories in creation order and shows an unrelated display
        name, so on a machine with several profiles the plain "open Chrome" shortcuts land in
        whichever one Chrome picks. ``--profile-directory`` is the only way to say which, and
        it needs Chrome's real executable: ``open -a`` / ``start chrome`` take a URL but not
        Chrome's own flags.

        ``url`` is None when the page could not be written; Chrome is still raised on the right
        profile, since the progress message carries the steps either way.
        """
        from omnia.plugins.smart_notes.integration.external.browser import (
            chrome_executable,
        )

        if executable is None and profile is not None:
            executable = chrome_executable(self._platform)
        if executable and profile is not None:
            argv = [executable, f"--profile-directory={profile.directory}"]
            self._runner.spawn([*argv, url] if url else argv)
            return
        if url is None:  # nothing to open and no profile to aim at
            return
        if self._platform == "darwin":
            self._runner.spawn(["open", "-a", "Google Chrome", url])
        elif self._platform.startswith("win"):
            self._runner.spawn(["cmd", "/c", "start", "chrome", url])
        else:
            self._runner.spawn(["google-chrome", url])

    # -- launch an ALREADY-installed clipper (Open / Reload buttons) ---------------------------

    def launch(self, integration: Integration) -> str:
        """Open or reload an already-installed integration; return a line for the user.

        Separate from :meth:`install` because the two answer different questions. Install is a
        long job that clones, builds and copies; this is the short one a user wants when the
        thing is already there and they just want it in front of them — a desktop app that was
        quit, or an extension that needs picking up an edit.

        Args:
            integration: The registered integration to launch.

        Returns:
            A short sentence naming what happened, shown next to the button.

        Raises:
            InstallError: When it cannot be launched, with the reason a user can act on.
        """
        if integration.install_kind == "desktop":
            return self._open_installed_desktop()
        if integration.install_kind == "web":
            return self._reload_web_extension(integration)
        raise InstallError(
            Text(
                "{name} cannot be opened from here.", "Không mở được {name} từ đây."
            ).format(name=integration.name)
        )

    def _open_installed_desktop(self) -> str:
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

    def _reload_web_extension(self, integration: Integration) -> str:
        """Reload the extension wherever it is loaded, and show its Settings.

        Chrome gives an outside process no way to reload an unpacked extension — a ``chrome://``
        URL is dropped from the command line and DevTools ``loadUnpacked`` is session-only — but
        it does open an extension's OWN page. So this opens the clipper's options page with
        ``?omnia-reload=1``, and the extension does the rest: that page stores a flag, calls
        ``chrome.runtime.reload()``, and the fresh service worker reopens Settings.

        The id cannot be hard-coded. An unpacked extension with no manifest ``key`` gets an id
        derived from its path, so it differs per machine and has to be read out of the profile
        Chrome recorded it in — and NOT only out of the last-used one. A user whose Chrome is
        sitting in "Default" while the clipper runs in "Profile 3" was told a running extension
        was not loaded, and pointed at a button that is not on screen in that state. So the
        search walks every profile (preferred first, so the working case is unchanged), Chrome
        is opened on the profile that actually has it, and failing that the message names the
        page and the folder that finish the job.
        """
        from omnia.plugins.smart_notes.integration.external.browser import (
            chrome_executable,
            locate_extension,
        )

        # Resolved ONCE and handed to _open_chrome, which would otherwise sweep the same
        # candidate paths again for the same click.
        executable = chrome_executable(self._platform)
        if executable is None:
            raise InstallError(
                Text(
                    "Google Chrome is not installed on this machine, so there is nothing to "
                    "reload. The Omnia Web Clipper is a Chrome extension.",
                    "Máy này chưa cài Google Chrome, nên không có gì để nạp lại. Omnia Web "
                    "Clipper là một tiện ích của Chrome.",
                )
            )
        profiles = self._chrome_profiles()
        if not profiles:
            raise InstallError(
                Text(
                    "Could not tell which Chrome profile to use. Open Chrome once, then try "
                    "again.",
                    "Không xác định được nên dùng profile Chrome nào. Hãy mở Chrome một lần, "
                    "rồi thử lại.",
                )
            )
        source_dir = self._clones_dir / integration.key
        located = locate_extension(
            profiles,
            name=integration.name,
            source_dir=source_dir,
            platform=self._platform,
        )
        if located is None:
            raise InstallError(self._not_loaded_message(integration, profiles))
        # The token rides along with the reload. The extension cannot read the token file the
        # desktop clipper uses, and asking a user to copy a secret by hand to make a button work
        # is a step most will not complete; the page stores it and strips it from its own URL.
        url = f"chrome-extension://{located.extension_id}/{_WEB_OPTIONS_PAGE}?omnia-reload=1"
        token = ""
        try:
            token = (self._token_provider() or "").strip()
        except Exception:  # a token we cannot read must not stop a reload
            get_logger("smart_notes").exception(
                "clipper: could not read the lookup token"
            )
        if token:
            url += f"&omnia-token={quote(token, safe='')}"
        self._open_chrome(url, located.profile, executable=executable)
        return t(
            "Reloading in Chrome profile {profile}…",
            "Đang nạp lại trong profile Chrome {profile}…",
            profile=repr(located.profile.name),
        )

    def _not_loaded_message(
        self, integration: Integration, profiles: list[ChromeProfile]
    ) -> str:
        """Explain that nothing was found, and name something the user can act on NOW.

        The state this fires in is "installed and up to date": the install button reads "Up to
        date" and is disabled, so telling the user to click Set up… names a control that is not
        on their screen. What IS available is the finish-install page the install already wrote
        and the cloned folder itself, so the message hands over both, plus the profiles that
        were searched — the fastest way for a user to spot that they loaded it into a profile
        Chrome has since forgotten.
        """
        # Display names collide routinely (Chrome's own defaults are "Person 1", "Person 2",
        # and users rename by account — three of the reporting machine's profiles are
        # "personal"), so a bare name list cannot tell the user WHICH one Chrome forgot. The
        # directory is the disambiguator, shown only when it adds information.
        checked = ", ".join(
            f"{p.name} ({p.directory})" if p.name != p.directory else p.directory
            for p in profiles
        )
        page = self._install_page_path(integration)
        folder = self._clones_dir / integration.key
        if not page.is_file():
            return Text(
                "{name} is not loaded in any of your Chrome profiles (searched: {checked}). "
                "Load it once and Reload will work from then on: in Chrome open "
                "chrome://extensions, turn on Developer mode, click 'Load unpacked' and pick "
                "{folder}.",
                "{name} chưa được nạp trong profile Chrome nào của bạn (đã tìm: {checked}). "
                "Hãy nạp nó một lần, từ đó Nạp lại sẽ chạy: trong Chrome mở "
                "chrome://extensions, bật Developer mode, bấm 'Load unpacked' rồi chọn "
                "{folder}.",
            ).format(name=integration.name, checked=checked, folder=folder)
        return Text(
            "{name} is not loaded in any of your Chrome profiles (searched: {checked}). "
            "Load it once and Reload will work from then on: in Chrome open "
            "chrome://extensions, turn on Developer mode, click 'Load unpacked' and pick "
            "{folder}. The same steps, with copy buttons, are on the page this add-on wrote: "
            "paste {page} into Chrome's address bar.",
            "{name} chưa được nạp trong profile Chrome nào của bạn (đã tìm: {checked}). "
            "Hãy nạp nó một lần, từ đó Nạp lại sẽ chạy: trong Chrome mở "
            "chrome://extensions, bật Developer mode, bấm 'Load unpacked' rồi chọn "
            "{folder}. Các bước này, kèm nút sao chép, có trên trang add-on đã tạo: dán "
            "{page} vào thanh địa chỉ của Chrome.",
        ).format(
            name=integration.name, checked=checked, folder=folder, page=page.as_uri()
        )

    # -- install state (Install / Upgrade / Up-to-date button) --------------------------------

    def status(self, integration: Integration) -> dict[str, bool]:
        """Return ``{"installed", "upgrade"}`` for ``integration``'s Integrations-tab button.

        * ``installed`` — a prior install wrote the commit marker into the clone.
        * ``upgrade`` — the integration's remote ``main`` HEAD differs from the installed commit,
          i.e. there are new commits to pull + rebuild.

        A network failure on the remote lookup is treated as "no upgrade" so a flaky connection
        never shows a false Upgrade prompt (the button just stays "Up to date").
        """
        if not integration.repo_url or not integration.install_kind:
            return {"installed": False, "upgrade": False}
        marker = self._clones_dir / integration.key / _MARKER
        if not marker.is_file():
            return {"installed": False, "upgrade": False}
        installed = marker.read_text(encoding="utf-8").strip()
        remote = self._remote_head(integration)
        return {"installed": True, "upgrade": bool(remote) and remote != installed}

    def _write_marker(self, src: Path) -> None:
        """Record the just-installed commit SHA so :meth:`status` can detect a later upgrade.

        Best-effort: if ``rev-parse`` fails the marker is simply not written (the button then
        shows "Install" again rather than crashing the install).
        """
        if not src.is_dir():
            return
        try:
            sha = self._runner.run_capture(
                ["git", "-C", str(src), "rev-parse", "HEAD"]
            ).strip()
        except InstallError:
            return
        if sha:
            (src / _MARKER).write_text(sha, encoding="utf-8")

    def _remote_head(self, integration: Integration) -> str:
        """The remote ``main`` HEAD SHA, or ``""`` if it can't be reached."""
        try:
            out = self._runner.run_capture(
                ["git", "ls-remote", integration.repo_url, "refs/heads/main"]
            )
        except InstallError:
            return ""
        first = out.strip().split("\n", 1)[0] if out.strip() else ""
        return first.split()[0] if first else ""

    # -- shared: git clone / pull -------------------------------------------------------------

    def _clone_or_update(self, integration: Integration, progress: Progress) -> Path:
        dest = self._clones_dir / integration.key
        if (dest / ".git").is_dir():
            progress(
                t("Updating {name}…", "Đang cập nhật {name}…", name=integration.name)
            )
            self._runner.run(["git", "-C", str(dest), "pull", "--ff-only"])
        else:
            progress(t("Cloning {name}…", "Đang tải {name} về…", name=integration.name))
            dest.parent.mkdir(parents=True, exist_ok=True)
            self._runner.run(
                ["git", "clone", "--depth", "1", integration.repo_url, str(dest)]
            )
        return dest
