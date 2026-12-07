"""``ContractVendor``: omnia-infer's API contract copied out of the pinned tag archive, and
nothing that could pass for a server install."""

from __future__ import annotations

import ast
import hashlib
import json
import sys
import zipfile
from pathlib import Path

import pytest

from scripts import REPO_ROOT
from scripts.packaging.contract_vendor import MANIFEST_NAME, ContractVendor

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

    def test_a_member_climbing_out_of_the_package_is_never_written(
        self, tmp_path: Path, monkeypatch
    ):
        archive = tmp_path / "a.zip"
        with zipfile.ZipFile(archive, "w") as zipped:
            zipped.writestr("omnia-infer-0.7.0/src/omnia_infer/__init__.py", "")
            zipped.writestr(
                "omnia-infer-0.7.0/src/omnia_infer/client/../../../escaped.py", ""
            )
        monkeypatch.setattr(
            ContractVendor, "SHA256", hashlib.sha256(archive.read_bytes()).hexdigest()
        )

        ContractVendor(tmp_path / "vendor" / "universal").extract(archive)

        assert [p.name for p in tmp_path.rglob("escaped.py")] == []

    def test_a_sibling_manifest_records_the_pin_and_every_files_hash(
        self, tmp_path: Path, monkeypatch
    ):
        archive = _archive(tmp_path / "a.zip")
        digest = hashlib.sha256(archive.read_bytes()).hexdigest()
        monkeypatch.setattr(ContractVendor, "SHA256", digest)
        target = ContractVendor(tmp_path / "universal").extract(archive)

        manifest = json.loads(
            (tmp_path / "universal" / MANIFEST_NAME).read_text(encoding="utf-8")
        )

        assert manifest["version"] == ContractVendor.VERSION
        assert manifest["sha256"] == digest
        assert set(manifest["files"]) == {
            "__init__.py",
            "client/__init__.py",
            "client/schemas/values.py",
        }
        for rel, expected in manifest["files"].items():
            assert hashlib.sha256((target / rel).read_bytes()).hexdigest() == expected
        # Written with LF on every OS: a Windows re-vendor is no whole-file diff.
        assert b"\r\n" not in (tmp_path / "universal" / MANIFEST_NAME).read_bytes()

    def test_an_archive_that_is_not_the_pin_is_refused(self, tmp_path: Path):
        archive = _archive(tmp_path / "a.zip")

        with pytest.raises(SystemExit, match="is not omnia-infer"):
            ContractVendor(tmp_path / "universal").extract(archive)

        assert not (tmp_path / "universal" / "omnia_infer").exists()
        assert not (tmp_path / "universal" / MANIFEST_NAME).exists()


class TestThePin:
    def test_it_is_the_runtime_s_own_pin(self):
        from omnia.core.system.native_runtimes.omnia_infer import spec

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

    def test_the_tree_matches_its_manifest_and_the_current_pin(self):
        # Catches a stale committed tree: bumping VERSION/SHA256 without re-running
        # vendor() (which would otherwise keep old client code while CI stays green) leaves
        # the manifest's own pin behind the class's, failing the first assertion below.
        manifest = json.loads((_VENDORED / MANIFEST_NAME).read_text(encoding="utf-8"))
        assert (manifest["version"], manifest["sha256"]) == (
            ContractVendor.VERSION,
            ContractVendor.SHA256,
        )
        package = _VENDORED / "omnia_infer"
        on_disk = {p.relative_to(package).as_posix() for p in package.rglob("*.py")}
        assert set(manifest["files"]) == on_disk
        for rel, expected in manifest["files"].items():
            assert hashlib.sha256((package / rel).read_bytes()).hexdigest() == expected

    def test_it_imports_only_stdlib(self):
        """Pure-Python-only is a house rule the module docstring remembers (ADR, §vendoring)
        but nothing enforced: re-vendoring a client that grows a third-party import (e.g.
        ``httpx``) would pass CI and only hard-fail at Anki startup, on Windows and macOS
        alike. Walk every module's own AST rather than importing it — the vendored package
        is stdlib-only by contract, not necessarily importable outside a real install.
        """
        package = _VENDORED / "omnia_infer"
        roots: set[str] = set()
        for path in package.rglob("*.py"):
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    roots.update(alias.name.split(".")[0] for alias in node.names)
                elif (
                    isinstance(node, ast.ImportFrom) and node.level == 0 and node.module
                ):
                    roots.add(node.module.split(".")[0])

        assert roots <= set(sys.stdlib_module_names) | {"omnia_infer"}
