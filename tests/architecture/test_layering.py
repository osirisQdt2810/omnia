"""The coupling rules of CLAUDE.md and CONVENTIONS, checked on every import, lazy ones included.

- ``core`` never imports ``plugins``: seams do not know which features use them.
- A plugin never imports another plugin (ADR-019): a capability is offered through a core
  registry. Nor does it import the section package it sits in, and a section package imports
  nothing but what sits below it: a section is a folder of plugins, not a shared library.
- A ``domain`` package is pure logic: it imports no ``aqt``/``anki`` when it loads.
- Every package's ``__init__`` says, in its docstring, what the package is responsible for.
"""

from __future__ import annotations

import ast

import pytest

from tests.architecture.source_tree import ImportRef, ModuleFile, SourceTree
from tests.conftest import REPO_ROOT


@pytest.fixture(scope="module")
def tree() -> SourceTree:
    return SourceTree(REPO_ROOT)


def _where(module: ModuleFile, ref: ImportRef) -> str:
    return f"{module.path.relative_to(REPO_ROOT).as_posix()}:{ref.line}: {ref.module}"


def _top(dotted: str) -> str:
    return dotted.partition(".")[0]


class _Plugins:
    """Which package of ``omnia.plugins`` is a plugin: the one whose ``__init__`` registers it.

    Plugins nest under their section (``omnia.plugins.grading.typed_accuracy``) or sit at the top
    (``omnia.plugins.smart_notes``), so a plugin is found by what its ``__init__`` does, not by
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
        assert "omnia.plugins.smart_notes" in plugins.packages
        assert "omnia.plugins.grading.typed_accuracy" in plugins.packages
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

    def test_a_domain_package_loads_without_anki(self, tree):
        domain = [
            module
            for module in tree.under("omnia")
            if "domain" in module.name.split(".")
        ]
        found = [
            _where(module, ref)
            for module in domain
            for ref in module.imports()
            if ref.runs_at_load and _top(ref.module) in ("aqt", "anki")
        ]

        assert domain, "no domain package found; is this test reading the tree?"
        assert found == []

    def test_every_package_init_has_a_docstring(self, tree):
        bare = [
            module.path.relative_to(REPO_ROOT).as_posix()
            for module in tree.packages("omnia")
            if not ast.get_docstring(module.tree)
        ]

        assert bare == []
