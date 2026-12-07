"""What ``scripts/packaging/vendor_deps.py`` leaves in ``vendor/universal`` (shipped in the add-on).

pip's ``--target`` install also writes console-script launchers into ``bin/``; each starts with
the absolute path of the interpreter that ran it, a path under the vendoring developer's home
folder. Nothing imports them, and the add-on must not carry them.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from scripts import REPO_ROOT
from scripts.packaging.vendor_deps import DependencyVendor


class TestConsoleScriptsAreNotVendored:
    def test_the_scripts_folder_is_removed(self, tmp_path: Path):
        (tmp_path / "bin").mkdir()
        (tmp_path / "bin" / "pyrsa-keygen").write_text("#!/home/someone/python\n")
        (tmp_path / "rsa").mkdir()
        (tmp_path / "rsa" / "__init__.py").write_text("")

        DependencyVendor._strip_scripts(tmp_path)

        assert not (tmp_path / "bin").exists()
        assert (tmp_path / "rsa" / "__init__.py").is_file()

    def test_a_tree_without_scripts_is_left_alone(self, tmp_path: Path):
        DependencyVendor._strip_scripts(tmp_path)

        assert tmp_path.is_dir()

    def test_the_committed_vendor_tree_carries_none(self):
        assert not (REPO_ROOT / "vendor" / "universal" / "bin").exists()


@pytest.fixture
def staged_vendor(tmp_path: Path, monkeypatch):
    """A :class:`DependencyVendor` over a throwaway repo root, its ``_pip`` a no-op."""
    (tmp_path / "requirements").mkdir()
    (tmp_path / "requirements" / "requirements-vendor.txt").write_text("somepkg==1\n")
    universal_dir = tmp_path / "vendor" / "universal"
    universal_dir.mkdir(parents=True)
    (universal_dir / "omnia_infer").mkdir()
    (universal_dir / "omnia_infer" / "__init__.py").write_text("# the old contract\n")

    monkeypatch.setattr(DependencyVendor, "_pip", lambda *args: None)
    return DependencyVendor(tmp_path)


class TestStagingSwap:
    def test_a_failed_fetch_leaves_the_old_tree_untouched(
        self, staged_vendor, monkeypatch
    ):
        # The network fetch (ContractVendor.vendor) fails the way an offline run does: the
        # rmtree-before-fetch bug would wipe vendor/universal with nothing to show for it.
        from scripts.packaging.contract_vendor import ContractVendor

        def _offline(self):
            raise OSError("offline")

        monkeypatch.setattr(ContractVendor, "vendor", _offline)

        with pytest.raises(OSError, match="offline"):
            staged_vendor.vendor()

        marker = staged_vendor.universal_dir / "omnia_infer" / "__init__.py"
        assert marker.read_text() == "# the old contract\n"
        assert not staged_vendor.universal_dir.parent.joinpath(
            "universal.staging"
        ).exists()

    def test_a_successful_fetch_swaps_the_staged_tree_in(
        self, staged_vendor, monkeypatch
    ):
        from scripts.packaging.contract_vendor import ContractVendor

        def _fetch(self) -> Path:
            target = self.universal_dir / "omnia_infer"
            target.mkdir(parents=True)
            (target / "__init__.py").write_text("# the new contract\n")
            return target

        monkeypatch.setattr(ContractVendor, "vendor", _fetch)

        staged_vendor.vendor()

        marker = staged_vendor.universal_dir / "omnia_infer" / "__init__.py"
        assert marker.read_text() == "# the new contract\n"
        assert not staged_vendor.universal_dir.parent.joinpath(
            "universal.staging"
        ).exists()

    def test_a_swap_that_cannot_move_the_new_tree_in_keeps_the_old_one(
        self, staged_vendor, monkeypatch
    ):
        # Windows: a file Anki still holds makes the rename fail. The old tree must be back
        # whole under its name, never half-deleted as rmtree(ignore_errors=True) left it.
        from scripts.packaging.contract_vendor import ContractVendor

        monkeypatch.setattr(ContractVendor, "vendor", lambda self: None)
        plain_rename = Path.rename

        def held_rename(self, target):
            if self.name == "universal.staging":
                raise PermissionError("in use")
            return plain_rename(self, target)

        monkeypatch.setattr(Path, "rename", held_rename)

        with pytest.raises(PermissionError):
            staged_vendor.vendor()

        marker = staged_vendor.universal_dir / "omnia_infer" / "__init__.py"
        assert marker.read_text() == "# the old contract\n"
        assert not staged_vendor.universal_dir.with_name("universal.old").exists()

    def test_an_old_tree_that_cannot_be_deleted_is_said_not_swallowed(
        self, staged_vendor, monkeypatch, capsys
    ):
        from scripts.packaging import vendor_deps
        from scripts.packaging.contract_vendor import ContractVendor

        monkeypatch.setattr(ContractVendor, "vendor", lambda self: None)
        plain_rmtree = vendor_deps.shutil.rmtree

        def held_rmtree(path, ignore_errors=False):
            if Path(path).name == "universal.old":
                return  # a file still in use: nothing deleted, no error raised
            plain_rmtree(path, ignore_errors=ignore_errors)

        monkeypatch.setattr(vendor_deps.shutil, "rmtree", held_rmtree)

        staged_vendor.vendor()

        assert staged_vendor.universal_dir.is_dir()
        assert "universal.old" in capsys.readouterr().out
