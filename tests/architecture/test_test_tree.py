"""The test tree stays a package tree, so a test file can move with the module it tests.

pytest imports a test module by its package path (``tests.core.test_x``) only when every folder
above it is a package. Inside that tree a helper is imported by the same path
(``from tests.conftest import FakeCard``), never by a bare name that only resolves when its
folder happens to be on ``sys.path``. And a test reaches the repo through ``REPO_ROOT`` or
``SRC_ROOT``, not through its own depth (``Path(__file__).parents[2]``), which changes the day
the file moves. ``tests/smoke`` and ``tests/benchmarks`` are scripts run by path, outside these
rules.
"""

from __future__ import annotations

import ast

import pytest

from tests.architecture.source_tree import SourceTree
from tests.conftest import REPO_ROOT


def _mentions_file(node: ast.AST) -> bool:
    return any(isinstance(n, ast.Name) and n.id == "__file__" for n in ast.walk(node))


def _climbs_from_file(node: ast.AST) -> bool:
    """``<…__file__…>.parents[N]``, ``<…>.parent.parent`` or ``dirname(dirname(<…>))``."""
    if isinstance(node, ast.Subscript) and isinstance(node.value, ast.Attribute):
        return node.value.attr == "parents" and _mentions_file(node.value.value)
    if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Attribute):
        return node.attr == node.value.attr == "parent" and _mentions_file(node.value)
    if isinstance(node, ast.Call) and node.args and isinstance(node.args[0], ast.Call):
        inner = node.args[0]
        return (
            ast.unparse(node.func).endswith("dirname")
            and ast.unparse(inner.func).endswith("dirname")
            and _mentions_file(inner)
        )
    return False


@pytest.fixture(scope="module")
def tree() -> SourceTree:
    return SourceTree(REPO_ROOT)


class TestTheTestTree:
    def test_every_test_folder_is_a_documented_package(self, tree):
        scripts = [tree.tests_root / folder for folder in tree.SCRIPT_FOLDERS]
        folders = {
            path.parent
            for path in tree.tests_root.rglob("*.py")
            if "__pycache__" not in path.parts
            and not any(path.is_relative_to(folder) for folder in scripts)
        }
        missing = sorted(
            folder.relative_to(REPO_ROOT).as_posix()
            for folder in folders
            if not (folder / "__init__.py").is_file()
            or not ast.get_docstring(
                ast.parse((folder / "__init__.py").read_text(encoding="utf-8"))
            )
        )

        assert missing == [], "add an __init__.py with a docstring to each"

    def test_helpers_are_imported_by_package_path(self, tree):
        stems = {
            module.name.rpartition(".")[2]
            for module in tree.under("tests")
            if not module.is_package
        }
        bare = [
            f"{module.path.relative_to(REPO_ROOT).as_posix()}:{ref.line}: {ref.module}"
            for module in tree.collected_tests()
            for ref in module.imports()
            if ref.module.partition(".")[0] in stems
        ]

        assert bare == [], "import these as tests.<package>.<module>"

    def test_no_test_reaches_the_repo_through_its_own_depth(self, tree):
        found = [
            module.path.relative_to(REPO_ROOT).as_posix()
            for module in tree.collected_tests()
            if module.name != "tests.conftest"
            and any(_climbs_from_file(node) for node in ast.walk(module.tree))
        ]

        assert found == [], "use REPO_ROOT / SRC_ROOT from tests.conftest"
