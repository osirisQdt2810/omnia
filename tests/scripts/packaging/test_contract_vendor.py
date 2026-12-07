"""``ContractVendor``: omnia-infer's API contract copied out of the pinned tag archive, and
nothing that could pass for a server install."""

from __future__ import annotations

import hashlib
import zipfile
from pathlib import Path

import pytest

from scripts import REPO_ROOT
from scripts.packaging.contract_vendor import ContractVendor

_VENDORED = REPO_ROOT / "vendor" / "universal"


def _archive(path: Path) -> Path:
    """A tag archive in GitHub's layout: the contract, and the server around it."""
    with zipfile.ZipFile(path, "w") as zipped:
        zipped.writestr(
            "omnia-infer-0.7.0/src/omnia_infer/__init__.py", "__version__ = 1\n"
        )
        zipped.writestr("omnia-infer-0.7.0/src/omnia_infer/client/__init__.py", "")
        zipped.writestr(
            "omnia-infer-0.7.0/src/omnia_infer/client/schemas/values.py", ""
        )
        zipped.writestr(
            "omnia-infer-0.7.0/src/omnia_infer/client/__pycache__/x.pyc", ""
        )
        zipped.writestr("omnia-infer-0.7.0/src/omnia_infer/cli.py", "")
        zipped.writestr("omnia-infer-0.7.0/src/omnia_infer/server/app.py", "")
        zipped.writestr("omnia-infer-0.7.0/pyproject.toml", "")
    return path


class TestExtract:
    def test_only_the_contract_is_copied(self, tmp_path: Path, monkeypatch):
        archive = _archive(tmp_path / "a.zip")
        digest = hashlib.sha256(archive.read_bytes()).hexdigest()
        monkeypatch.setattr(ContractVendor, "SHA256", digest)

        target = ContractVendor(tmp_path / "universal").extract(archive)

        copied = sorted(p.relative_to(target).as_posix() for p in target.rglob("*.py"))
        assert copied == [
            "__init__.py",
            "client/__init__.py",
            "client/schemas/values.py",
        ]
        assert not list((tmp_path / "universal").glob("*.dist-info"))

    def test_an_archive_that_is_not_the_pin_is_refused(self, tmp_path: Path):
        archive = _archive(tmp_path / "a.zip")

        with pytest.raises(SystemExit, match="is not omnia-infer"):
            ContractVendor(tmp_path / "universal").extract(archive)

        assert not (tmp_path / "universal" / "omnia_infer").exists()


class TestThePin:
    def test_it_is_the_runtime_s_own_pin(self):
        from omnia.core.runtime.omnia_infer import spec

        assert ContractVendor.VERSION == spec.VERSION
        assert f"#sha256={ContractVendor.SHA256}" in spec.PACKAGE


class TestTheCommittedCopy:
    def test_it_holds_the_contract_and_no_server(self):
        package = _VENDORED / "omnia_infer"

        assert (package / "__init__.py").is_file()
        assert (package / "client" / "__init__.py").is_file()
        assert {p.name for p in package.iterdir()} <= {
            "__init__.py",
            "client",
            "__pycache__",
        }

    def test_nothing_reads_it_as_an_installed_distribution(self):
        assert not list(_VENDORED.glob("omnia_infer*.dist-info"))
        assert not list(_VENDORED.glob("omnia_infer_client*"))
