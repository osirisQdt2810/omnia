"""The tree stays shallow and each folder stays readable (CONVENTIONS, "Package structure").

- R4: a package holds at most :data:`MAX_SUBPACKAGES` direct subpackages. The section roots are
  the exceptions, pinned at their size: ``omnia.plugins`` holds the seven settings sections and
  ``omnia.gui`` the same seven plus ``shell``.
- R5: no package sits more than :data:`MAX_DEPTH` levels below ``omnia``
  (``omnia.core.intelligence.providers.llm.gemini`` is as deep as it goes).
"""

from __future__ import annotations

import pytest

from tests.architecture import layout_ratchet
from tests.architecture.source_tree import ModuleFile, SourceTree
from tests.conftest import REPO_ROOT

MAX_SUBPACKAGES = 6
MAX_DEPTH = 5

#: ``{package: subpackages}`` of the section roots, which hold one subpackage per section.
SECTION_ROOTS = {"omnia.plugins": 7, "omnia.gui": 8}


@pytest.fixture(scope="module")
def tree() -> SourceTree:
    return SourceTree(REPO_ROOT)


def subpackages(tree: SourceTree, package: ModuleFile) -> list[str]:
    prefix = package.name + "."
    return [
        p.name
        for p in tree.packages(package.name)
        if p.name.startswith(prefix) and "." not in p.name[len(prefix) :]
    ]


def wide_offenders(tree: SourceTree) -> set[str]:
    """R4: packages with more direct subpackages than they may hold."""
    return {
        package.name
        for package in tree.packages("omnia")
        if len(subpackages(tree, package))
        > SECTION_ROOTS.get(package.name, MAX_SUBPACKAGES)
    }


def deep_offenders(tree: SourceTree) -> set[str]:
    """R5: packages deeper than :data:`MAX_DEPTH` below ``omnia``."""
    return {
        package.name
        for package in tree.packages("omnia")
        if package.name.count(".") > MAX_DEPTH
    }


def root_size_offenders(tree: SourceTree) -> set[str]:
    """R4: section roots that hold another number of subpackages than they are pinned to."""
    held = {name: len(subpackages(tree, tree.modules[name])) for name in SECTION_ROOTS}
    return {f"{n}={count}" for n, count in held.items() if count != SECTION_ROOTS[n]}


class TestPackageShape:
    def test_no_package_holds_more_than_six_subpackages(self, tree):
        layout_ratchet.check("R4", wide_offenders(tree))

    def test_no_package_is_deeper_than_five(self, tree):
        layout_ratchet.check("R5", deep_offenders(tree))

    def test_the_section_roots_hold_what_they_are_pinned_to(self, tree):
        layout_ratchet.check("R4-roots", root_size_offenders(tree))


class TestTheRulesBite:
    def test_a_wide_and_a_deep_package_are_found(self):
        fresh = SourceTree(REPO_ROOT)
        names = ["omnia.core.fake"] + [f"omnia.core.fake.p{i}" for i in range(7)]
        names.append("omnia.core.fake.p0.a.b.c")
        for name in names:
            fresh.modules[name] = ModuleFile(
                name, REPO_ROOT / "fake" / "__init__.py", source='"""Fake."""\n'
            )
        assert "omnia.core.fake" in wide_offenders(fresh)
        assert "omnia.core.fake.p0.a.b.c" in deep_offenders(fresh)
