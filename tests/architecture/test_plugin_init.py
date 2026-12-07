"""A plugin's ``__init__`` holds its component and nothing else (CONVENTIONS, "Package structure").

The registered class is the plugin's front door; its helpers live in the plugin's own
subpackages, each named for what its code does, where they can be found, tested and reused.
Module-level constants that configure the component may stay beside it; a second class or a
loose function may not. Beside the ``__init__`` the plugin's folder holds one module, its
``config.py`` (R11); everything else is in a subpackage.
"""

from __future__ import annotations

import ast

import pytest

from tests.architecture import layout_ratchet
from tests.architecture.source_tree import SourceTree
from tests.conftest import REPO_ROOT

#: The one module a registered component's folder holds beside its ``__init__``.
PLUGIN_ROOT_MODULES = frozenset({"config"})


def _registered_inits() -> list:
    tree = SourceTree(REPO_ROOT)
    return [
        module
        for module in tree.packages("omnia.plugins")
        if "@register(" in module.source
    ]


@pytest.fixture(scope="module")
def inits() -> list:
    found = _registered_inits()
    assert found, "no plugin __init__ found; is this test reading the tree?"
    return found


class TestAPluginInitHoldsOnlyItsComponent:
    def test_one_class_the_registered_one(self, inits):
        wrong = {}
        for module in inits:
            classes = [n for n in module.tree.body if isinstance(n, ast.ClassDef)]
            registered = [
                c
                for c in classes
                if any("register" in ast.unparse(d) for d in c.decorator_list)
            ]
            if len(classes) != 1 or len(registered) != 1:
                wrong[module.name] = [c.name for c in classes]

        assert wrong == {}

    def test_no_loose_function(self, inits):
        wrong = {
            module.name: [
                n.name
                for n in module.tree.body
                if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))
            ]
            for module in inits
        }

        assert {name: found for name, found in wrong.items() if found} == {}


def root_offenders(tree: SourceTree) -> set[str]:
    """R11: modules beside a registered component's ``__init__`` other than its config."""
    wrong = set()
    for module in tree.packages("omnia.plugins"):
        if "@register(" not in module.source:
            continue
        own = {m.name.rpartition(".")[2] for m in tree.own_modules(module)}
        wrong.update(f"{module.name}:{stem}" for stem in own - PLUGIN_ROOT_MODULES)
        wrong.update(f"{module.name}:no-{stem}" for stem in PLUGIN_ROOT_MODULES - own)
    return wrong


class TestAPluginRootHoldsOnlyItsConfig:
    def test_the_root_holds_init_and_config_only(self):
        layout_ratchet.check("R11", root_offenders(SourceTree(REPO_ROOT)))
