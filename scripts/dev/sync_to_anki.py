"""One command that takes a fresh clone of this repo to a working add-on in your Anki.

    python -m scripts.dev.sync_to_anki

That is the whole developer install. It checks what a clone needs, fixes what it can, and
assembles the add-on into Anki's ``addons21`` — so the only manual step left is restarting
Anki. Re-run it any time; it is idempotent and never touches your ``user_files`` (config,
secrets, downloaded voices).

What it does, in order:

1. **Checks the interpreter** — 3.10+ (Anki's minimum), so the add-on's own code can load.
2. **Checks the clone is complete** — ``vendor/universal`` (committed) must be there, because
   the add-on's third-party deps come from it at runtime and Anki never pip-installs. If it is
   missing (a sparse or partial clone), it re-vendors via ``scripts.packaging.vendor_deps``.
3. **Reports the LFS state of the piper voices** — the ``.onnx`` weights are Git LFS. Pointer
   files are HARMLESS: the add-on downloads the voice it needs on first use. It is a note, not
   an error, so a clone without ``git lfs`` still gets a working add-on.
4. **Assembles the add-on** into ``addons21/omnia`` via :mod:`scripts.packaging.install_addon` —
   links where the OS allows (edits are live), junctions + copies on a Windows box without
   Developer Mode.
5. **Tells you whether Anki is running**, since add-ons are only (re)loaded at startup.

Options:
    --dev        also create ``.venv`` and install the test tooling (pytest/ruff/black/mypy)
                 plus the pre-commit hooks — only needed to run the suite or to commit.
    --copy       copy instead of linking (a snapshot; re-run this script after every edit).
    --submodules fetch the companion clippers and the reference model gateway under
                 ``3rdparty/`` (none of them needed by the add-on).
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path
from typing import Optional

from scripts import REPO_ROOT
from scripts.console import Utf8Console
from scripts.packaging.anki_folders import AnkiFolders
from scripts.packaging.install_addon import AddonInstaller


class CloneSync:
    """The checks and fixes that take a clone to an installable add-on (module docstring)."""

    MIN_PYTHON = (3, 10)
    #: A Git LFS pointer is a small text file starting with this line; the real weights are binary.
    LFS_POINTER_PREFIX = b"version https://git-lfs"
    # How to recognise a running Anki on a POSIX box, in the order they are tried.
    #
    # NOT ``pgrep -f anki``: ``-f`` matches the whole command line, and this script is called
    # ``sync_to_anki.py`` from a repo path that usually contains "anki" — so it always matched
    # ITSELF and told every macOS/Linux user to quit an Anki that was not running.
    #
    # Two patterns because there are two builds. The classic app bundle runs a binary actually
    # named ``anki`` (``-x`` is an exact name match, which the script cannot satisfy). The launcher
    # build runs ``…/AnkiProgramFiles/.venv/bin/python -c "import aqt…"``, whose process name is
    # just ``python`` — only the command line identifies it, and that string cannot appear in this
    # script's own.
    _POSIX_ANKI_PROBES = (
        ["pgrep", "-x", "anki"],
        ["pgrep", "-f", "AnkiProgramFiles"],
    )

    def __init__(self, repo_root: Path = REPO_ROOT) -> None:
        self._repo_root = repo_root

    @staticmethod
    def check_python() -> bool:
        """Refuse an interpreter older than Anki's minimum, which cannot run the add-on's code."""
        if sys.version_info < CloneSync.MIN_PYTHON:
            print(
                f"ERROR: Python {'.'.join(map(str, CloneSync.MIN_PYTHON))}+ required "
                f"(this is {sys.version.split()[0]}). Anki bundles 3.13."
            )
            return False
        print(f"OK  python {sys.version.split()[0]}")
        return True

    def ensure_vendor(self) -> bool:
        """Make sure ``vendor/universal`` holds the runtime deps; re-vendor if the clone lacks it.

        These are committed, so a normal clone already has them — this only rescues a partial or
        sparse clone. An add-on shipped without them fails at the first ``import pydantic``.
        """
        universal = self._repo_root / "vendor" / "universal"
        packages = (
            [p.name for p in universal.iterdir() if not p.name.startswith(("bin", "."))]
            if universal.is_dir()
            else []
        )
        if packages:
            print(f"OK  vendor/universal ({len(packages)} entries)")
            return True
        print("!   vendor/universal is empty — re-vendoring the runtime deps")
        return self._run(
            [sys.executable, "-m", "scripts.packaging.vendor_deps"],
            why="the add-on's deps must be vendored; Anki never pip-installs",
        )

    def report_voice_models(self) -> None:
        """Say whether the piper weights are real files or LFS pointers — never fail on it."""
        piper = self._repo_root / "models" / "piper"
        weights = sorted(piper.glob("*.onnx")) if piper.is_dir() else []
        if not weights:
            print("--  models/piper: no .onnx weights (fetched on first use)")
            return
        # Read only the prefix: a real weight is ~60 MB, and slurping each one to look at 23 bytes
        # would make a status line cost more memory than the whole install.
        pointers = [w for w in weights if self._starts_with(w, self.LFS_POINTER_PREFIX)]
        if pointers:
            print(
                f"--  models/piper: {len(pointers)}/{len(weights)} weights are Git LFS pointers.\n"
                "    Fine to leave: Omnia downloads a voice on first use. Run `git lfs pull`\n"
                "    only if you want them available offline right away."
            )
        else:
            print(f"OK  models/piper: {len(weights)} voice weight(s) present")

    def install_dev_tooling(self) -> bool:
        """Create ``.venv`` if absent and install the test tooling + pre-commit hooks into it.

        Into a venv rather than the active interpreter, because the dev environment deliberately
        MIRRORS Anki's bundled runtime: it holds test tooling only, never a third-party runtime
        dep of the add-on. Those come solely from ``vendor/universal`` at runtime, and a pip copy
        sitting in front of the vendored one would let the suite pass on a package the shipped
        add-on does not actually carry.
        """
        venv = self._repo_root / ".venv"
        if not venv.is_dir() and not self._run(
            [sys.executable, "-m", "venv", str(venv)],
            why="the project's dev virtualenv",
        ):
            return False
        python = self._venv_python(venv)
        if not python.exists():
            print(f"  ! no interpreter at {python}")
            return False
        ok = self._run(
            [
                str(python),
                "-m",
                "pip",
                "install",
                "-q",
                "-r",
                str(self._repo_root / "requirements" / "requirements-dev.txt"),
            ],
            why="pytest / ruff / black / mypy",
        )
        if ok:
            # A pre-commit that will not install is not fatal to the add-on install — say so and
            # carry on, so a dev still ends up with a working Anki.
            self._run([str(python), "-m", "pre_commit", "install"], why="git hooks")
            activate = (
                r".venv\Scripts\activate"
                if sys.platform.startswith("win")
                else "source .venv/bin/activate"
            )
            print(f"    dev env ready — activate it with:  {activate}")
        return ok

    def fetch_submodules(self) -> bool:
        """Fetch the companion clippers and the model gateway under ``3rdparty/``."""
        return self._run(
            ["git", "submodule", "update", "--init", "--recursive"],
            why="the companion clippers and the model gateway under 3rdparty/",
        )

    @staticmethod
    def anki_is_running() -> bool:
        """Best-effort check so the final message can say 'restart' rather than 'start'."""
        try:
            if sys.platform.startswith("win"):
                out = subprocess.run(
                    ["tasklist", "/FI", "IMAGENAME eq anki.exe"],
                    capture_output=True,
                    text=True,
                    check=False,
                ).stdout.lower()
                return "anki.exe" in out
            for probe in CloneSync._POSIX_ANKI_PROBES:
                out = subprocess.run(
                    probe, capture_output=True, text=True, check=False
                ).stdout
                if out.strip():
                    return True
            return False
        except OSError:
            return False

    def _run(self, command: list[str], *, why: str) -> bool:
        """Run ``command`` in the repo, streaming its output. Returns True on success."""
        print(f"\n> {' '.join(command)}   ({why})")
        try:
            subprocess.run(command, cwd=self._repo_root, check=True)
        except (subprocess.CalledProcessError, FileNotFoundError) as exc:
            print(f"  ! failed: {exc}")
            return False
        return True

    @staticmethod
    def _starts_with(path: Path, prefix: bytes) -> bool:
        """True if ``path`` begins with ``prefix``, reading only that many bytes."""
        try:
            with path.open("rb") as handle:
                return handle.read(len(prefix)) == prefix
        except OSError:
            return False

    @staticmethod
    def _venv_python(venv: Path) -> Path:
        """The interpreter inside ``venv`` on this platform."""
        if sys.platform.startswith("win"):
            return venv / "Scripts" / "python.exe"
        return venv / "bin" / "python"


def main(argv: Optional[list[str]] = None) -> int:
    """Check the clone, fix what it can, and install the add-on into this machine's Anki."""
    Utf8Console.enable()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--dev",
        action="store_true",
        help="also create .venv and install the test tooling + pre-commit hooks",
    )
    parser.add_argument(
        "--copy", action="store_true", help="copy instead of linking (snapshot install)"
    )
    parser.add_argument(
        "--submodules", action="store_true", help="also fetch the companion clippers"
    )
    args = parser.parse_args(argv)
    sync = CloneSync()

    print(f"Omnia -> Anki   (repo: {REPO_ROOT})")
    print(f"Anki base:      {AnkiFolders.base()}")
    print("-" * 72)

    if not sync.check_python():
        return 1
    if not sync.ensure_vendor():
        return 1
    sync.report_voice_models()
    if args.submodules and not sync.fetch_submodules():
        return 1
    if args.dev and not sync.install_dev_tooling():
        return 1

    print("-" * 72)
    target = AddonInstaller().install(copy=args.copy)

    print("-" * 72)
    if sync.anki_is_running():
        print("Anki is RUNNING — quit and reopen it to load this build.")
    else:
        print("Start Anki to load this build.")
    print(f"Then: Tools -> Omnia.   (installed at {target})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
