"""The tree stays shallow and each folder stays readable (CONVENTIONS, "Package structure").

- R4: a package holds at most :data:`MAX_SUBPACKAGES` direct subpackages. The section roots are
  the exceptions, pinned at their size: ``omnia.plugins`` holds the seven settings sections and
  ``omnia.gui`` the same seven plus ``shell``.
- R5: no package sits more than :data:`MAX_DEPTH` levels below ``omnia``
  (``omnia.core.intelligence.providers.llm.gemini`` is as deep as it goes). Two exceptions sit
  one level deeper: a provider sub-package under a ``providers.<kind>.vendors`` package (a
  provider spanning more than one file, ``…tts.vendors.edge``), and a package of one sample's
  own code (``omnia.plugins.samples.sample.<name>…``, ADR-108), where the sample's folder is the
  one level a plugin does not have (``…sample.interview_prep.study_path.decks``).
"""

from __future__ import annotations

import pytest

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


def _is_provider_package(name: str) -> bool:
    """A provider spanning more than one file, as a sub-package of a ``vendors`` package."""
    parent = name.rpartition(".")[0]
    return parent.startswith("omnia.core.intelligence.providers.") and parent.endswith(
        ".vendors"
    )


#: The package one sample's own code sits under, one level deeper than a plugin's (ADR-108).
SAMPLE_ROOT = "omnia.plugins.samples.sample."


def _allowed_depth(name: str) -> int:
    """:data:`MAX_DEPTH`, one more for a provider package or one sample's own code."""
    return MAX_DEPTH + (_is_provider_package(name) or name.startswith(SAMPLE_ROOT))


def deep_offenders(tree: SourceTree) -> set[str]:
    """R5: packages deeper than they may sit below ``omnia`` (:func:`_allowed_depth`)."""
    return {
        package.name
        for package in tree.packages("omnia")
        if package.name.count(".") > _allowed_depth(package.name)
    }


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

    def test_only_a_provider_package_may_sit_one_level_deeper(self):
        fresh = SourceTree(REPO_ROOT)
        for name in (
            "omnia.core.intelligence.providers.tts.vendors.fake",
            "omnia.core.intelligence.providers.tts.vendors.fake.inner",
        ):
            fresh.modules[name] = ModuleFile(
                name, REPO_ROOT / "fake" / "__init__.py", source='"""Fake."""\n'
            )
        offenders = deep_offenders(fresh)
        assert "omnia.core.intelligence.providers.tts.vendors.fake" not in offenders
        assert "omnia.core.intelligence.providers.tts.vendors.fake.inner" in offenders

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
