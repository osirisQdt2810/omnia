"""A real Anki on a scratch base folder, never the maintainer's (:class:`IsolatedAnki`).

The base folder is made fresh under a scratch directory: its own profile, collection and
``addons21``. Omnia is assembled into it by the developer installer
(:class:`~scripts.packaging.install_addon.AddonInstaller`, linking the source, so the run shoots
the working tree) with a ``user_files`` of its own; beside it sits a three-line driver add-on
that hands over to :mod:`scripts.dev.guide_shots.driver` once the profile opens.

Anki runs on the ``offscreen`` Qt platform (no window appears, nothing takes the focus) with
Chromium's GPU off, which offscreen needs for its webviews. Its virtual screen is 1920×1200
(:data:`SCREEN`) rather than the platform's 800×800: Qt keeps a message box inside the screen,
and on the small one a long button label was cut. Only the process this class started is ever
stopped: never a ``pkill`` by name, which would also match the maintainer's Anki.
"""

from __future__ import annotations

import contextlib
import io
import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Optional

from scripts import REPO_ROOT
from scripts.dev.guide_shots.job import JOB_ENV, RunJob
from scripts.dev.guide_shots.launcher import MARKER
from scripts.packaging.install_addon import AddonInstaller

#: The driver add-on Anki loads after Omnia (add-ons load in folder-name order).
DRIVER_STUB = '''"""Guide-shots driver: a scratch-only add-on written by scripts.dev.guide_shots."""

import os
import sys

if os.environ.get({env!r}):
    if {repo!r} not in sys.path:
        sys.path.insert(0, {repo!r})
    from scripts.dev.guide_shots.driver import GuideShotsDriver

    GuideShotsDriver.install(os.environ[{env!r}])
'''


#: The offscreen platform's one screen: wide enough for any dialog, at the platform's own
#: density (96 dpi, a pixel ratio of 1), so a picture's pixels do not change with it.
SCREEN = {
    "screens": [
        {
            "name": "guide-shots",
            "x": 0,
            "y": 0,
            "width": 1920,
            "height": 1200,
            "logicalDpi": 96,
            "logicalBaseDpi": 96,
            "dpr": 1,
        }
    ]
}
#: Where :data:`SCREEN` is written, in the scratch folder (Anki's working directory there).
SCREEN_FILE = "screen.json"


class IsolatedAnki:
    """Builds a scratch Anki base folder, runs Anki on it once, and waits for it."""

    PROFILE = "Guide shots"
    ADDON_FOLDER = "omnia"
    DRIVER_FOLDER = "omnia_guide_shots"

    def __init__(
        self,
        scratch: Path,
        anki_python: Path,
        *,
        repo_root: Path = REPO_ROOT,
        cdp_port: Optional[int] = None,
    ) -> None:
        """Args:
        scratch: A directory the run owns; the base folder is made inside it.
        anki_python: Anki's own interpreter (the launcher build's ``.venv`` python).
        repo_root: The checkout whose add-on is shot.
        cdp_port: Expose the webviews to Chrome DevTools on this port, for debugging a list.
        """
        self._scratch = scratch
        self._python = anki_python
        self._repo = repo_root
        self._cdp_port = cdp_port

    @property
    def base(self) -> Path:
        """The scratch Anki base folder."""
        return self._scratch / "anki-base"

    @property
    def log(self) -> Path:
        """Where Anki's console output goes."""
        return self._scratch / "anki.log"

    def prepare(self) -> None:
        """Make the base folder, assemble Omnia into it, and write the driver add-on."""
        self.refuse_real_base(self.base, self._scratch)
        self.base.mkdir(parents=True, exist_ok=True)
        (self.base / MARKER).write_text("scratch Anki base for guide shots\n")
        addons = self.base / "addons21"
        # The installer tells a developer to restart their Anki: not this one's business.
        with contextlib.redirect_stdout(io.StringIO()):
            AddonInstaller(self._repo).install(target=addons / self.ADDON_FOLDER)
        driver = addons / self.DRIVER_FOLDER
        driver.mkdir(parents=True, exist_ok=True)
        (driver / "__init__.py").write_text(
            DRIVER_STUB.format(env=JOB_ENV, repo=str(self._repo)), encoding="utf-8"
        )
        (driver / "manifest.json").write_text(
            json.dumps({"name": "Omnia guide shots (scratch driver)"}), encoding="utf-8"
        )
        (self._scratch / SCREEN_FILE).write_text(json.dumps(SCREEN), encoding="utf-8")

    def run(self, job: RunJob, *, timeout_s: float) -> int:
        """Run Anki on the scratch base until the driver quits it; return its exit code.

        Raises:
            subprocess.TimeoutExpired: Anki was still running after ``timeout_s``; it has been
                stopped.
        """
        job_path = self._scratch / "job.json"
        job.write(job_path)
        launcher = Path(__file__).resolve().parent / "launcher.py"
        with self.log.open("w", encoding="utf-8") as log:
            process = subprocess.Popen(
                [str(self._python), str(launcher), str(self.base), self.PROFILE],
                env=self.environment(job_path),
                # The screen file is named relative to it: Qt splits the platform's options
                # on ":", which a Windows drive letter would break.
                cwd=str(self._scratch),
                stdout=log,
                stderr=subprocess.STDOUT,
            )
            try:
                return process.wait(timeout=timeout_s)
            except subprocess.TimeoutExpired:
                process.terminate()
                try:
                    process.wait(timeout=15)
                except subprocess.TimeoutExpired:
                    process.kill()
                raise

    def environment(self, job_path: Path) -> dict[str, str]:
        """The child's environment: offscreen, GPU off, US English, the job, no real base."""
        env = dict(os.environ)
        # Anki honours ANKI_BASE; ``-b`` wins over it, and dropping it leaves no doubt.
        env.pop("ANKI_BASE", None)
        env[JOB_ENV] = str(job_path)
        env["QT_QPA_PLATFORM"] = f"offscreen:configfile={SCREEN_FILE}"
        # The same numbers and dates on every machine (see AnkiLauncher.run).
        env["LANG"] = env["LC_ALL"] = "en_US.UTF-8"
        flags = ["--disable-gpu", "--lang=en-US"]
        if self._cdp_port:
            env["QTWEBENGINE_REMOTE_DEBUGGING"] = str(self._cdp_port)
            flags.append("--remote-allow-origins=*")
        env["QTWEBENGINE_CHROMIUM_FLAGS"] = " ".join(flags)
        return env

    @staticmethod
    def real_bases() -> list[Path]:
        """Every place an Anki keeps its real profiles by default, on any platform."""
        home = Path.home()
        bases = [
            home / "Library" / "Application Support" / "Anki2",
            home / ".local" / "share" / "Anki2",
            home / "Anki2",
        ]
        for variable in ("APPDATA", "XDG_DATA_HOME", "ANKI_BASE"):
            value = os.environ.get(variable)
            if value:
                bases.append(
                    Path(value) if variable == "ANKI_BASE" else Path(value) / "Anki2"
                )
        return bases

    @classmethod
    def refuse_real_base(cls, path: Path, scratch: Path) -> None:
        """Refuse ``path`` unless it sits inside ``scratch`` and inside no real Anki base.

        Raises:
            ValueError: ``path`` is, or is inside, a real Anki base folder, or outside
                ``scratch``.
        """
        resolved = path.resolve()
        for real in cls.real_bases():
            if resolved == real.resolve() or resolved.is_relative_to(real.resolve()):
                raise ValueError(f"refusing {path}: it is a real Anki base folder")
        if not resolved.is_relative_to(scratch.resolve()):
            raise ValueError(f"refusing {path}: it is outside the scratch folder")

    @staticmethod
    def default_python() -> Path:
        """Where the Anki launcher build keeps its interpreter on this platform.

        ``OMNIA_ANKI_PYTHON`` wins (a classic build, a custom install).
        """
        override = os.environ.get("OMNIA_ANKI_PYTHON")
        if override:
            return Path(override)
        home = Path.home()
        if sys.platform == "darwin":
            program = home / "Library" / "Application Support" / "AnkiProgramFiles"
        elif sys.platform.startswith("win"):
            local = os.environ.get("LOCALAPPDATA", str(home / "AppData" / "Local"))
            return Path(local) / "AnkiProgramFiles" / ".venv" / "Scripts" / "python.exe"
        else:
            program = home / ".local" / "share" / "AnkiProgramFiles"
        return program / ".venv" / "bin" / "python"
