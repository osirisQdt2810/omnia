"""Every implementation of an interface is its own subpackage (CONVENTIONS, "Package structure").

- R17: a package that defines an interface (an abstract class, read by what it is:
  :mod:`tests.architecture.interfaces`) holds only its interface module (named for its concept,
  ``strategies/strategy.py``, ADR-110), its registry and the modules its implementations share.
  A module beside the interface module that subclasses it is an implementation lying flat: it
  moves into a subpackage of its own, whose ``__init__`` exports the class and whose modules sit
  inside (``listening.activity.standard``, ADR-109). A subclass that other classes subclass in
  turn is shared by those implementations and may stay beside it
  (``native_runtimes.managed.VenvRuntime``). A ``Protocol`` is structural (nothing subclasses
  it), so it is no interface here.
"""

from __future__ import annotations

import pytest

from tests.architecture.interfaces import Interfaces, base_name, classes
from tests.architecture.source_tree import ModuleFile, SourceTree
from tests.conftest import REPO_ROOT


@pytest.fixture(scope="module")
def tree() -> SourceTree:
    return SourceTree(REPO_ROOT)


def _subclassed(tree: SourceTree) -> set[str]:
    """Every class name some class under ``omnia`` names as a base."""
    return {
        base_name(base)
        for module in tree.under("omnia")
        for node in classes(module)
        for base in node.bases
    }


def flat_implementations(tree: SourceTree) -> set[str]:
    """R17: the dotted name of each class that subclasses a sibling module's abstract class."""
    shared = _subclassed(tree)
    interfaces = Interfaces(tree)
    found = set()
    for package in tree.packages("omnia"):
        modules = tree.own_modules(package)
        interfaces_here = {
            node.name: module.name
            for module in modules
            for node in classes(module)
            if interfaces.is_abstract(module, node)
        }
        for module in modules:
            imported = {
                (ref.module, name) for ref in module.imports() for name in ref.names
            }
            for node in classes(module):
                for base in map(base_name, node.bases):
                    home = interfaces_here.get(base)
                    if (
                        home is not None
                        and home != module.name
                        and (home, base) in imported
                        and node.name not in shared
                    ):
                        found.add(f"{module.name}.{node.name}")
    return found


class TestImplementations:
    def test_no_implementation_lies_flat_beside_its_interface(self, tree):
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
        subclass = "from omnia.fake.base import Base\nclass {0}(Base): ...\n"
        _fake(fresh, "omnia", '"""Fake."""\n', package=True)
        _fake(fresh, "omnia.fake", '"""Fake."""\n', package=True)
        _fake(fresh, "omnia.fake.base", contract)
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

    def test_a_protocol_is_no_interface(self):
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
