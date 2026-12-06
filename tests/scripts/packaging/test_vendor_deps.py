"""What ``scripts/packaging/vendor_deps.py`` leaves in ``vendor/universal`` (shipped in the add-on).

pip's ``--target`` install also writes console-script launchers into ``bin/``; each starts with
the absolute path of the interpreter that ran it, a path under the vendoring developer's home
folder. Nothing imports them, and the add-on must not carry them.
"""

from __future__ import annotations

from pathlib import Path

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
