"""Vendor ``requirements/requirements-vendor.txt`` into the repo-root ``vendor/universal``.

Anki does not pip-install for users, so runtime deps are bundled with the add-on and added
to ``sys.path`` at startup. Every vendored dep is **pure-Python and cross-platform** so a
single ``.ankiaddon`` works on both macOS and Windows — there is no per-OS binary anymore.

Pydantic v1 has a pure-Python core, but pip prefers its compiled wheel when one exists, so
this installs it with ``--no-binary pydantic`` to force the pure-Python build. After the
install, any stray ``*.so``/``*.pyd`` and ``__pycache__`` are stripped as a safety net.

Usage:
    python -m scripts.packaging.vendor_deps
"""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

from scripts import REPO_ROOT
from scripts.console import Utf8Console


class DependencyVendor:
    """Installs ``requirements-vendor.txt`` into ``vendor/universal``, pure-Python only."""

    #: Packages forced to their pure-Python build (pip otherwise prefers a compiled wheel).
    PURE_PYTHON_ONLY = ("pydantic",)

    def __init__(self, repo_root: Path = REPO_ROOT) -> None:
        self.universal_dir = repo_root / "vendor" / "universal"
        self.req_file = repo_root / "requirements" / "requirements-vendor.txt"

    def vendor(self) -> None:
        """Install every vendored dep, pure-Python, into a clean ``vendor/universal``.

        Staged into a sibling temp dir, swapped in only once pip's install AND the
        contract's network fetch have both succeeded: an offline run (or any failure below)
        must leave ``vendor/universal`` exactly as it was, never wiped with nothing to show
        for it.
        """
        if not self._has_real_requirements():
            print("requirements-vendor.txt has no packages — nothing to vendor.")
            return

        staging = self.universal_dir.parent / f"{self.universal_dir.name}.staging"
        shutil.rmtree(staging, ignore_errors=True)
        staging.mkdir(parents=True, exist_ok=True)
        ready = False
        try:
            self._pip(
                "install",
                "--no-compile",
                "--upgrade",
                "--no-binary",
                ",".join(self.PURE_PYTHON_ONLY),
                "--target",
                str(staging),
                "-r",
                str(self.req_file),
            )
            self._strip_native(staging)
            self._strip_scripts(staging)
            leftover = [
                str(p) for pattern in ("*.so", "*.pyd") for p in staging.rglob(pattern)
            ]
            if leftover:
                raise SystemExit(f"Binary artifacts remain after strip: {leftover}")
            # omnia-infer's API contract is files of the server's own archive, not a
            # distribution pip can install on its own (0.7): copied out of the pinned tag.
            from scripts.packaging.contract_vendor import ContractVendor

            ContractVendor(staging).vendor()
            ready = True
        finally:
            if not ready:
                shutil.rmtree(staging, ignore_errors=True)
        self._swap_in(staging)
        print(f"Vendored pure-Python deps into {self.universal_dir}")

    def _swap_in(self, staging: Path) -> None:
        """Replace ``vendor/universal`` with ``staging``: the old tree moved aside, deleted last.

        A rename moves a whole tree or nothing, where a delete can stop halfway: on Windows,
        with Anki holding a file of the linked add-on, the old tree is never left half-deleted
        under the name the add-on loads. Whatever of it cannot be deleted afterwards is said.
        """
        aside = self.universal_dir.with_name(f"{self.universal_dir.name}.old")
        shutil.rmtree(aside, ignore_errors=True)
        if self.universal_dir.exists():
            self.universal_dir.rename(aside)
        try:
            staging.rename(self.universal_dir)
        except OSError:
            if aside.exists():
                aside.rename(self.universal_dir)
            raise
        shutil.rmtree(aside, ignore_errors=True)
        if aside.exists():
            print(f"Could not delete {aside} (a file still in use): delete it by hand.")

    def _has_real_requirements(self) -> bool:
        """Whether the requirements file names at least one package."""
        if not self.req_file.exists():
            return False
        return any(
            line.strip() and not line.strip().startswith("#")
            for line in self.req_file.read_text(encoding="utf-8").splitlines()
        )

    @staticmethod
    def _pip(*args: str) -> None:
        cmd = [sys.executable, "-m", "pip", *args]
        print(" ".join(cmd))
        subprocess.run(cmd, check=True)

    @staticmethod
    def _strip_native(root: Path) -> None:
        """Remove any compiled artifacts + bytecode caches (must stay pure-Python)."""
        for pattern in ("*.so", "*.pyd"):
            for binary in root.rglob(pattern):
                binary.unlink()
        for cache in root.rglob("__pycache__"):
            shutil.rmtree(cache, ignore_errors=True)

    @staticmethod
    def _strip_scripts(root: Path) -> None:
        """Remove ``bin/``: the console-script launchers pip writes beside the packages.

        Nothing imports them, and each starts with the absolute path of the interpreter that
        vendored it (a path under the vendoring developer's home folder), which the add-on
        must not carry.
        """
        shutil.rmtree(root / "bin", ignore_errors=True)


def main() -> None:
    """Vendor the deps of this checkout."""
    Utf8Console.enable()
    DependencyVendor().vendor()


if __name__ == "__main__":
    main()
