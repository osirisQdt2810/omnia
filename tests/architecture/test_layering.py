"""The coupling rules of CLAUDE.md and CONVENTIONS, checked on every import, lazy ones included.

- ``core`` never imports ``plugins``: seams do not know which features use them.
- A plugin never imports another plugin (ADR-019): a capability is offered through a core
  registry. Nor does it import the section package it sits in, and a section package imports
  nothing but what sits below it: a section is a folder of plugins, not a shared library.
- Pure code is marked, not foldered (R13): a package whose ``__init__`` docstring has a line
  starting ``Pure:`` (covering every module below it), or a module whose own docstring has one,
  imports no ``aqt``/``anki`` when it loads.
- Every package's ``__init__`` says, in its docstring, what the package is responsible for.
"""

from __future__ import annotations

import ast

import pytest

from tests.architecture.source_tree import ImportRef, ModuleFile, SourceTree
from tests.conftest import REPO_ROOT

#: The docstring line that marks a package or module as pure.
PURE_MARK = "Pure:"
#: How many marks the tree carries at least, so the check cannot pass on an unmarked tree, nor
#: on one that lost most of its marks to a refactor (153 today; kept a margin below that, not
#: pinned exactly, so a legitimate consolidation does not have to bump this with it).
MIN_PURE_MARKS = 140


@pytest.fixture(scope="module")
def tree() -> SourceTree:
    return SourceTree(REPO_ROOT)


def _where(module: ModuleFile, ref: ImportRef) -> str:
    return f"{module.path.relative_to(REPO_ROOT).as_posix()}:{ref.line}: {ref.module}"


def _top(dotted: str) -> str:
    return dotted.partition(".")[0]


#: ``{package: the plugin package it belongs to}`` for code a component owns outside its own
#: folder. The samples' own code (ADR-108) sits beside the Sample Library, not inside it, so
#: that ``library`` is what is generic about managing samples and ``sample`` what samples are
#: made of; the library hosts the sample features, so ``sample`` counts as its code.
OWNED_BY = {"omnia.plugins.samples.sample": "omnia.plugins.samples.library"}


class _Plugins:
    """Which package of ``omnia.plugins`` is a plugin: the one whose ``__init__`` registers it.

    Plugins nest under their section (``omnia.plugins.grading.answer_grading``) or sit at the top
    (``omnia.plugins.intelligence.smart_notes``), so a plugin is found by what its ``__init__`` does, not by
    its depth.
    """

    def __init__(self, tree: SourceTree) -> None:
        self.packages = frozenset(
            module.name
            for module in tree.packages("omnia.plugins")
            if "@register(" in module.source
        )
        self.sections = frozenset(
            module.name
            for module in tree.packages("omnia.plugins")
            if module.name.count(".") >= 2
            and not self.of(module.name)
            and module.name != "omnia.plugins"
        )

    def of(self, dotted: str) -> str:
        """The plugin package ``dotted`` belongs to; ``""`` outside every plugin."""
        for package, owner in OWNED_BY.items():
            if dotted == package or dotted.startswith(package + "."):
                return owner
        found = ""
        for package in self.packages:
            if (dotted == package or dotted.startswith(package + ".")) and len(
                package
            ) > len(found):
                found = package
        return found


@pytest.fixture(scope="module")
def plugins(tree) -> _Plugins:
    return _Plugins(tree)


def _marked(module: ModuleFile) -> bool:
    doc = ast.get_docstring(module.tree) or ""
    return any(line.strip().startswith(PURE_MARK) for line in doc.splitlines())


def pure_modules(tree: SourceTree) -> tuple[list[ModuleFile], int]:
    """The modules a ``Pure:`` mark covers, and how many marks there are."""
    marks = [m for m in tree.under("omnia") if _marked(m)]
    roots = tuple(m.name + "." for m in marks if m.is_package)
    covered = [m for m in tree.under("omnia") if _marked(m) or m.name.startswith(roots)]
    return covered, len(marks)


def impure_offenders(tree: SourceTree) -> set[str]:
    """R13: lines where a module a ``Pure:`` mark covers imports Anki at load."""
    covered, _ = pure_modules(tree)
    return {
        _where(module, ref)
        for module in covered
        for ref in module.imports()
        if ref.runs_at_load and _top(ref.module) in ("aqt", "anki")
    }


class TestLayering:
    def test_core_never_imports_a_plugin(self, tree):
        found = [
            _where(module, ref)
            for module in tree.under("omnia.core")
            for ref in module.imports()
            if ref.module == "omnia.plugins" or ref.module.startswith("omnia.plugins.")
        ]

        assert found == []

    def test_the_plugins_are_found(self, plugins):
        assert "omnia.plugins.intelligence.smart_notes" in plugins.packages
        assert "omnia.plugins.grading.answer_grading" in plugins.packages
        assert "omnia.plugins.grading" in plugins.sections

    def test_no_plugin_imports_another(self, tree, plugins):
        found = [
            _where(module, ref)
            for module in tree.under("omnia.plugins")
            if (own := plugins.of(module.name))
            for ref in module.imports()
            if ref.module == "omnia.plugins"
            or ref.module in plugins.sections
            or plugins.of(ref.module) not in ("", own)
        ]

        assert found == []

    def test_a_section_imports_only_what_sits_below_it(self, tree, plugins):
        found = [
            _where(module, ref)
            for module in tree.under("omnia.plugins")
            if module.name in plugins.sections
            for ref in module.imports()
            if ref.module.startswith("omnia.plugins")
            and not ref.module.startswith(module.name + ".")
        ]

        assert found == []

    def test_pure_code_loads_without_anki(self, tree):
        found = impure_offenders(tree)
        _, marks = pure_modules(tree)

        assert found == set()
        assert (
            marks >= MIN_PURE_MARKS
        ), f"only {marks} Pure: marks; is this test reading?"

    def test_the_pure_mark_bites(self):
        fresh = SourceTree(REPO_ROOT)
        fresh.modules["omnia.core.fake"] = ModuleFile(
            "omnia.core.fake",
            REPO_ROOT / "fake" / "__init__.py",
            source='"""Fake.\n\nPure: no Anki.\n"""\n',
        )
        fresh.modules["omnia.core.fake.glue"] = ModuleFile(
            "omnia.core.fake.glue",
            REPO_ROOT / "fake" / "glue.py",
            source="import aqt\n",
        )

        assert {o for o in impure_offenders(fresh) if o.endswith(": aqt")}

    def test_every_package_init_has_a_docstring(self, tree):
        bare = [
            module.path.relative_to(REPO_ROOT).as_posix()
            for module in tree.packages("omnia")
            if not ast.get_docstring(module.tree)
        ]

        assert bare == []
