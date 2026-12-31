"""The tree stays shallow and each folder stays readable (CONVENTIONS, "Package structure").

- R4: a package holds at most :data:`MAX_SUBPACKAGES` direct subpackages. The section roots are
  the exceptions, pinned at their size: ``omnia.plugins`` holds the seven settings sections and
  ``omnia.gui`` the same seven plus ``shell``; the provider layer holds one per provider kind.
- R5: no package sits more than :data:`MAX_DEPTH` levels below ``omnia``
  (``omnia.core.intelligence.providers.llm.gemini`` is as deep as it goes). One exception sits
  one level deeper: a package of one sample's own code (``omnia.plugins.samples.sample.<name>…``,
  ADR-108), where the sample's folder is the one level a plugin does not have
  (``…sample.shared_features.study_path.decks``). The other is an implementation of an
  interface: a package whose parent holds an interface module (one defining an abstract class,
  read by what it is: :mod:`tests.architecture.interfaces`, ADR-110) is one implementation of it
  (``…listening.activity.robust``, ADR-109), and may sit one level below the interface's
  package however deep that is, but no deeper.
"""

from __future__ import annotations

import pytest

from tests.architecture.interfaces import Interfaces
from tests.architecture.source_tree import ModuleFile, SourceTree
from tests.conftest import REPO_ROOT

MAX_SUBPACKAGES = 6
MAX_DEPTH = 5

#: ``{package: subpackages}`` of the packages that hold one subpackage per section or kind.
SECTION_ROOTS = {
    "omnia.plugins": 7,
    "omnia.gui": 8,
    # One subpackage per provider kind (four), beside the hub, the endpoints and the
    # omnia-infer client (ADR-176).
    "omnia.core.intelligence.providers": 7,
}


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


#: The package one sample's own code sits under, one level deeper than a plugin's (ADR-108).
SAMPLE_ROOT = "omnia.plugins.samples.sample."


def _allowed_depth(name: str) -> int:
    """:data:`MAX_DEPTH`, one more for one sample's own code."""
    return MAX_DEPTH + name.startswith(SAMPLE_ROOT)


def _is_implementation(tree: SourceTree, name: str) -> bool:
    """One implementation of an interface: its parent package holds an interface module."""
    return Interfaces(tree).package_holds_one(name.rpartition(".")[0])


def deep_offenders(tree: SourceTree) -> set[str]:
    """R5: packages deeper than they may sit below ``omnia`` (:func:`_allowed_depth`); an
    implementation of an interface may sit one level below its interface's package."""
    found = set()
    for package in tree.packages("omnia"):
        depth = package.name.count(".")
        if depth <= _allowed_depth(package.name):
            continue
        parent = package.name.rpartition(".")[0]
        within = parent.count(".") <= _allowed_depth(parent)
        if not (within and _is_implementation(tree, package.name)):
            found.add(package.name)
    return found


def root_size_offenders(tree: SourceTree) -> set[str]:
    """R4: section roots that hold another number of subpackages than they are pinned to."""
    held = {name: len(subpackages(tree, tree.modules[name])) for name in SECTION_ROOTS}
    return {f"{n}={count}" for n, count in held.items() if count != SECTION_ROOTS[n]}


class TestPackageShape:
    def test_no_package_holds_more_than_six_subpackages(self, tree):
        assert sorted(wide_offenders(tree)) == [], "R4"

    def test_no_package_is_deeper_than_five(self, tree):
        assert sorted(deep_offenders(tree)) == [], "R5"

    def test_the_section_roots_hold_what_they_are_pinned_to(self, tree):
        assert sorted(root_size_offenders(tree)) == [], "R4-roots"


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

    def test_an_implementation_may_sit_one_level_below_its_interface_and_no_more(self):
        fresh = SourceTree(REPO_ROOT)
        names = (
            "omnia.core.fake.a.b.c",
            "omnia.core.fake.a.b.c.impl",
            "omnia.core.fake.a.b.c.impl.inner",
            "omnia.core.fake.a.b.d",
            "omnia.core.fake.a.b.d.loose",
        )
        for name in names:
            fresh.modules[name] = ModuleFile(
                name, REPO_ROOT / "fake" / "__init__.py", source='"""Fake."""\n'
            )
        # Named for nothing in particular: the interface is found by its abstract class.
        fresh.modules["omnia.core.fake.a.b.c.shape"] = ModuleFile(
            "omnia.core.fake.a.b.c.shape",
            REPO_ROOT / "fake" / "shape.py",
            source="from abc import ABC\nclass Shape(ABC): ...\n",
        )
        offenders = deep_offenders(fresh)
        assert "omnia.core.fake.a.b.c.impl" not in offenders
        assert "omnia.core.fake.a.b.c.impl.inner" in offenders
        assert "omnia.core.fake.a.b.d.loose" in offenders

    def test_a_sample_package_may_sit_one_level_deeper_and_no_more(self):
        fresh = SourceTree(REPO_ROOT)
        for name in (
            "omnia.plugins.samples.sample.fake.feature.inner",
            "omnia.plugins.samples.sample.fake.feature.inner.deeper",
        ):
            fresh.modules[name] = ModuleFile(
                name, REPO_ROOT / "fake" / "__init__.py", source='"""Fake."""\n'
            )
        offenders = deep_offenders(fresh)
        assert "omnia.plugins.samples.sample.fake.feature.inner" not in offenders
        assert "omnia.plugins.samples.sample.fake.feature.inner.deeper" in offenders
