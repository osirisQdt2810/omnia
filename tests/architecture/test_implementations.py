"""Every implementation of an interface is its own subpackage (CONVENTIONS, "Package structure").

- R17: a package that defines an interface (an abstract class: ``ABC``, ``ABCMeta`` or an
  ``@abstractmethod``, usually in its ``contract`` module) holds only that contract, its
  registry and the modules its implementations share. A module beside the contract that
  subclasses it is an implementation lying flat: it moves into a subpackage of its own, whose
  ``__init__`` exports the class and whose modules sit inside (``listening.activity.standard``,
  ADR-109). A subclass that other classes subclass in turn is shared by those implementations
  and may stay beside the contract (``native_runtimes.managed.VenvRuntime``). A ``Protocol`` is
  structural (nothing subclasses it), so it is no contract here.
"""

from __future__ import annotations

import ast

import pytest

from tests.architecture.source_tree import ModuleFile, SourceTree
from tests.conftest import REPO_ROOT


@pytest.fixture(scope="module")
def tree() -> SourceTree:
    return SourceTree(REPO_ROOT)


def _name(node: ast.expr) -> str:
    """The last name of a base or decorator expression (``abc.ABC`` → ``ABC``)."""
    if isinstance(node, ast.Subscript):
        node = node.value
    if isinstance(node, ast.Attribute):
        return node.attr
    return node.id if isinstance(node, ast.Name) else ""


def _classes(module: ModuleFile) -> list[ast.ClassDef]:
    return [node for node in module.tree.body if isinstance(node, ast.ClassDef)]


def _is_abstract(node: ast.ClassDef) -> bool:
    """An ``ABC`` subclass, an ``ABCMeta`` class or one with an abstract method; never a Protocol."""
    bases = {_name(base) for base in node.bases}
    if "Protocol" in bases:
        return False
    if "ABC" in bases or any(_name(k.value) == "ABCMeta" for k in node.keywords):
        return True
    return any(
        _name(decorator) == "abstractmethod"
        for item in node.body
        if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef))
        for decorator in item.decorator_list
    )


def _subclassed(tree: SourceTree) -> set[str]:
    """Every class name some class under ``omnia`` names as a base."""
    return {
        _name(base)
        for module in tree.under("omnia")
        for node in _classes(module)
        for base in node.bases
    }


def flat_implementations(tree: SourceTree) -> set[str]:
    """R17: the dotted name of each class that subclasses a sibling module's abstract class."""
    shared = _subclassed(tree)
    found = set()
    for package in tree.packages("omnia"):
        modules = tree.own_modules(package)
        contracts = {
            node.name: module.name
            for module in modules
            for node in _classes(module)
            if _is_abstract(node)
        }
        for module in modules:
            imported = {
                (ref.module, name) for ref in module.imports() for name in ref.names
            }
            for node in _classes(module):
                for base in map(_name, node.bases):
                    home = contracts.get(base)
                    if (
                        home is not None
                        and home != module.name
                        and (home, base) in imported
                        and node.name not in shared
                    ):
                        found.add(f"{module.name}.{node.name}")
    return found


class TestImplementations:
    def test_no_implementation_lies_flat_beside_its_contract(self, tree):
        assert sorted(flat_implementations(tree)) == [], "R17"


def _fake(fresh: SourceTree, name: str, source: str, *, package: bool = False) -> None:
    filename = "__init__.py" if package else f"{name.rpartition('.')[2]}.py"
    fresh.modules[name] = ModuleFile(name, REPO_ROOT / "fake" / filename, source=source)


class TestTheRuleBites:
    def test_a_flat_implementation_is_found_and_a_subpackage_is_not(self):
        fresh = SourceTree(REPO_ROOT)
        fresh.modules.clear()
        contract = (
            "from abc import ABC, abstractmethod\n"
            "class Base(ABC):\n"
            "    @abstractmethod\n"
            "    def run(self): ...\n"
        )
        subclass = "from omnia.fake.contract import Base\nclass {0}(Base): ...\n"
        _fake(fresh, "omnia", '"""Fake."""\n', package=True)
        _fake(fresh, "omnia.fake", '"""Fake."""\n', package=True)
        _fake(fresh, "omnia.fake.contract", contract)
        _fake(fresh, "omnia.fake.loose", subclass.format("Loose"))
        _fake(fresh, "omnia.fake.good", '"""Fake."""\n', package=True)
        _fake(fresh, "omnia.fake.good.impl", subclass.format("Good"))
        _fake(fresh, "omnia.fake.shared", subclass.format("Shared"))
        _fake(
            fresh,
            "omnia.fake.good.deeper",
            "from omnia.fake.shared import Shared\nclass Deeper(Shared): ...\n",
        )
        assert flat_implementations(fresh) == {"omnia.fake.loose.Loose"}

    def test_a_protocol_is_no_contract(self):
        fresh = SourceTree(REPO_ROOT)
        fresh.modules.clear()
        _fake(fresh, "omnia", '"""Fake."""\n', package=True)
        _fake(fresh, "omnia.fake", '"""Fake."""\n', package=True)
        _fake(
            fresh,
            "omnia.fake.shape",
            "from typing import Protocol\nclass Shape(Protocol):\n    def area(self): ...\n",
        )
        _fake(
            fresh,
            "omnia.fake.square",
            "from omnia.fake.shape import Shape\nclass Square(Shape): ...\n",
        )
        assert flat_implementations(fresh) == set()
