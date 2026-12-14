"""The test tree stays a package tree, so a test file can move with the module it tests.

pytest imports a test module by its package path (``tests.core.test_x``) only when every folder
above it is a package. Inside that tree a helper is imported by the same path
(``from tests.conftest import FakeCard``), never by a bare name that only resolves when its
folder happens to be on ``sys.path``. And a test reaches the repo through ``REPO_ROOT`` or
``SRC_ROOT``, not through its own depth (``Path(__file__).parents[2]``), which changes the day
the file moves. ``tests/smoke`` and ``tests/benchmarks`` are scripts run by path, outside these
rules.

The tree mirrors what it tests: every folder under ``tests/core``, ``tests/plugins`` and
``tests/gui`` is a package at the same path under ``src/omnia``, and every folder under
``tests/scripts`` one under ``scripts``. A test then moves with its module, and a folder left
behind by a move is caught rather than kept as a stale address.
"""

from __future__ import annotations

import ast
from pathlib import Path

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


#: ``{test folder: source root}`` of the mirrored test trees.
MIRRORED = {
    "core": REPO_ROOT / "src" / "omnia" / "core",
    "plugins": REPO_ROOT / "src" / "omnia" / "plugins",
    "gui": REPO_ROOT / "src" / "omnia" / "gui",
    "scripts": REPO_ROOT / "scripts",
}
#: Test folders allowed to have no source package at their path, each with its reason.
UNMIRRORED: frozenset[str] = frozenset(
    {
        # The review gate's package lives with its composite action in
        # .github/actions/review-gate/review_gate/ (every repo's pipeline runs it from there);
        # these folders mirror that package.
        "tests/scripts/ci/review_gate",
        "tests/scripts/ci/review_gate/adjudication",
        "tests/scripts/ci/review_gate/findings",
        "tests/scripts/ci/review_gate/publish",
        "tests/scripts/ci/review_gate/rounds",
        "tests/scripts/ci/review_gate/sources",
        "tests/scripts/ci/review_gate/sources/hosted",
        "tests/scripts/ci/review_gate/sources/hosted/coderabbit",
        "tests/scripts/ci/review_gate/sources/hosted/cubic",
        "tests/scripts/ci/review_gate/sources/models",
        "tests/scripts/ci/review_gate/sources/models/diff",
        "tests/scripts/ci/review_gate/sources/models/providers",
        "tests/scripts/ci/review_gate/verdict",
        # Likewise the tech-debt collector's, in .github/actions/tech-debt/tech_debt/.
        "tests/scripts/ci/tech_debt",
        "tests/scripts/ci/tech_debt/issue",
    }
)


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


class TestTheTreeMirrorsTheSource:
    def test_every_test_folder_has_a_source_package_at_its_path(self, tree):
        orphans = []
        for folder, source_root in MIRRORED.items():
            test_root = tree.tests_root / folder
            for path in sorted(p for p in test_root.rglob("*") if p.is_dir()):
                if path.name == "__pycache__":
                    continue
                rel = path.relative_to(test_root)
                name = path.relative_to(REPO_ROOT).as_posix()
                if name in UNMIRRORED:
                    continue
                if not (source_root / rel / "__init__.py").is_file():
                    orphans.append(name)

        assert orphans == [], "move these to the path of the package they test"

    def test_the_allowlist_holds_only_real_orphans(self):
        stale = sorted(
            name
            for name in UNMIRRORED
            if not (REPO_ROOT / name).is_dir()
            or any(
                (
                    root / Path(name).relative_to(f"tests/{folder}") / "__init__.py"
                ).is_file()
                for folder, root in MIRRORED.items()
                if name.startswith(f"tests/{folder}/")
            )
        )

        assert stale == [], "drop these UNMIRRORED entries"
