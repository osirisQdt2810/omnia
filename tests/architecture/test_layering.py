"""The coupling rules of CLAUDE.md and CONVENTIONS, checked on every import, lazy ones included.

- ``core`` never imports ``plugins``: seams do not know which features use them.
- A plugin never imports another plugin (ADR-019): a capability is offered through a core
  registry.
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


def _plugin_of(dotted: str) -> str:
    """``omnia.plugins.<plugin>.…`` → ``<plugin>``; ``""`` outside a plugin."""
    parts = dotted.split(".")
    return parts[2] if parts[:2] == ["omnia", "plugins"] and len(parts) > 2 else ""


class TestLayering:
    def test_core_never_imports_a_plugin(self, tree):
        found = [
            _where(module, ref)
            for module in tree.under("omnia.core")
            for ref in module.imports()
            if ref.module == "omnia.plugins" or ref.module.startswith("omnia.plugins.")
        ]

        assert found == []

    def test_no_plugin_imports_another(self, tree):
        found = [
            _where(module, ref)
            for module in tree.under("omnia.plugins")
            if (own := _plugin_of(module.name))
            for ref in module.imports()
            if ref.module == "omnia.plugins" or _plugin_of(ref.module) not in ("", own)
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
