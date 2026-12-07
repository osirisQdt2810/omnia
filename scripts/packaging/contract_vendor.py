"""Vendor omnia-infer's API contract — ``omnia_infer/__init__.py`` and ``omnia_infer/client/``
— into ``vendor/universal``, pinned by the tag archive's sha256.

From 0.7 the client is a package inside the server's own distribution (``omnia_infer.client``,
stdlib only), not a distribution of its own: ``pip install`` would pull the whole gateway and
FastAPI. So this copies exactly those files out of the tagged source archive, after checking the
archive's digest, the same pin :mod:`omnia.core.runtime.omnia_infer.spec` installs the runtime
from (a test keeps the two in step).

**It can never be taken for a server install:** no ``*.dist-info`` is written (``pip`` and
``importlib.metadata`` see no ``omnia-infer`` here), and nothing but the contract is copied (no
``cli``, no server). Omnia never decides that omnia-infer is installed by importing it: that is
the runtime venv's own install marker. ``vendor/universal`` is APPENDED to Anki's ``sys.path``
only, and every runtime child process runs its own venv's interpreter with ``PYTHONPATH``
stripped (``native_runtime.process``), so the server never sees this copy.

Usage:
    python -m scripts.packaging.contract_vendor
"""

from __future__ import annotations

import hashlib
import shutil
import urllib.request
import zipfile
from pathlib import Path, PurePosixPath

from scripts import REPO_ROOT
from scripts.console import Utf8Console


class ContractVendor:
    """Copies ``omnia_infer/__init__.py`` + ``omnia_infer/client/**`` out of the pinned tag."""

    #: The omnia-infer tag; :data:`omnia.core.runtime.omnia_infer.spec.VERSION` names the same.
    VERSION = "0.7.0"
    ARCHIVE = f"https://github.com/osirisQdt2810/omnia-infer/archive/v{VERSION}.zip"
    SHA256 = "fab3611bdc87a89eb776863f382ca37a758a822bc9be99afeea56a16ba86e3f9"
    #: What is copied, relative to the archive's ``src/``.
    PACKAGE = "omnia_infer"

    def __init__(
        self, universal_dir: Path = REPO_ROOT / "vendor" / "universal"
    ) -> None:
        self.universal_dir = universal_dir

    def vendor(self, archive: Path | None = None) -> Path:
        """Download (unless ``archive`` is given), check, and copy; the vendored package."""
        if archive is None:
            archive = self.universal_dir.parent / f"omnia-infer-{self.VERSION}.zip"
            urllib.request.urlretrieve(self.ARCHIVE, archive)
            try:
                return self.extract(archive)
            finally:
                archive.unlink(missing_ok=True)
        return self.extract(archive)

    def extract(self, archive: Path) -> Path:
        """Copy the contract out of ``archive`` after checking its sha256.

        Raises:
            SystemExit: The archive is not the pinned one.
        """
        digest = hashlib.sha256(archive.read_bytes()).hexdigest()
        if digest != self.SHA256:
            raise SystemExit(
                f"{archive} is not omnia-infer v{self.VERSION}: sha256 {digest}"
            )
        target = self.universal_dir / self.PACKAGE
        shutil.rmtree(target, ignore_errors=True)
        with zipfile.ZipFile(archive) as zipped:
            for name in zipped.namelist():
                rel = self._contract_path(PurePosixPath(name))
                if rel is None:
                    continue
                dest = target.joinpath(*rel.parts)
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(zipped.read(name))
        print(f"Vendored omnia-infer v{self.VERSION}'s contract into {target}")
        return target

    def _contract_path(self, member: PurePosixPath) -> PurePosixPath | None:
        """``member``'s path under the package when it is part of the contract, else None."""
        parts = member.parts
        if len(parts) < 4 or parts[1:3] != ("src", self.PACKAGE) or member.name == "":
            return None
        rel = PurePosixPath(*parts[3:])
        if "__pycache__" in rel.parts or not rel.name.endswith(".py"):
            return None
        if rel.parts == ("__init__.py",) or rel.parts[0] == "client":
            return rel
        return None


def main() -> None:
    """Vendor the contract of this checkout's pin."""
    Utf8Console.enable()
    ContractVendor().vendor()


if __name__ == "__main__":
    main()
