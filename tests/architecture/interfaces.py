"""Which modules define an interface, read by what their classes ARE, never by a file name.

An interface is an abstract class: it lists ``ABC`` among its bases, takes the ``ABCMeta``
metaclass, declares an ``@abstractmethod``, or inherits an abstract method from an abstract base
and leaves it unimplemented (the Assistant's ``AssistantTool`` adds a shared shape to the agent's
``Tool`` and leaves ``run`` to each tool). A ``Protocol`` is structural (nothing subclasses it),
so it is no interface here. The module holding one is an *interface module*, named for its
concept (``strategies/strategy.py``, ``providers/llm/provider.py``) since ADR-110; the guards
that used to look for a ``contract`` module (R5's implementation allowance, R17) and R8's
naming read it from here instead.

A base is resolved the way Python would find it: a name the module defines itself, or one it
imports from another module of the tree (a ``from … import Base``); a name the tree cannot
resolve (a stdlib or third-party class) adds nothing but its own ``ABC``-ness.
"""

from __future__ import annotations

import ast
from functools import cached_property
from typing import Optional

from tests.architecture.source_tree import ModuleFile, SourceTree


def base_name(node: ast.expr) -> str:
    """The last name of a base or decorator expression (``abc.ABC`` → ``ABC``)."""
    if isinstance(node, ast.Subscript):
        node = node.value
    if isinstance(node, ast.Attribute):
        return node.attr
    return node.id if isinstance(node, ast.Name) else ""


def classes(module: ModuleFile) -> list[ast.ClassDef]:
    """The classes a module defines at its top level."""
    return [node for node in module.tree.body if isinstance(node, ast.ClassDef)]


def _methods(node: ast.ClassDef) -> dict[str, bool]:
    """``{method name: declared abstract}`` of the methods (and properties) a class defines."""
    found = {}
    for item in node.body:
        if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)):
            found[item.name] = any(
                base_name(d) == "abstractmethod" for d in item.decorator_list
            )
        elif isinstance(item, (ast.Assign, ast.AnnAssign)):
            targets = item.targets if isinstance(item, ast.Assign) else [item.target]
            for target in targets:
                if isinstance(target, ast.Name):
                    found[target.id] = False
    return found


def _declares_abc(node: ast.ClassDef) -> bool:
    bases = {base_name(base) for base in node.bases}
    return "ABC" in bases or any(base_name(k.value) == "ABCMeta" for k in node.keywords)


class Interfaces:
    """The abstract classes of a :class:`SourceTree`, and the modules that define them."""

    def __init__(self, tree: SourceTree) -> None:
        self._tree = tree

    def is_abstract(self, module: ModuleFile, node: ast.ClassDef) -> bool:
        """Whether ``node`` (a class of ``module``) is abstract (see the module docstring)."""
        if any(base_name(base) == "Protocol" for base in node.bases):
            return False
        return _declares_abc(node) or bool(self._open_methods(module.name, node.name))

    def abstract_classes(self, module: ModuleFile) -> list[str]:
        """The names of the abstract classes ``module`` defines."""
        return [node.name for node in classes(module) if self.is_abstract(module, node)]

    def is_interface_module(self, module: ModuleFile) -> bool:
        """``module`` defines at least one abstract class."""
        return bool(self.abstract_classes(module))

    def package_holds_one(self, package: str) -> bool:
        """``package`` has an own module that defines an abstract class."""
        found = self._tree.modules.get(package)
        if found is None:
            return False
        return any(self.is_interface_module(m) for m in self._tree.own_modules(found))

    # --- resolution -------------------------------------------------------------------------
    @cached_property
    def _by_module(self) -> dict[str, dict[str, ast.ClassDef]]:
        return {
            name: {node.name: node for node in classes(module)}
            for name, module in self._tree.modules.items()
            if name.startswith("omnia")
        }

    def _resolve(self, module: str, name: str) -> Optional[tuple[str, ast.ClassDef]]:
        """Where class ``name`` used in ``module`` is defined, if the tree defines it."""
        own = self._by_module.get(module, {})
        if name in own:
            return module, own[name]
        source = self._tree.modules.get(module)
        if source is None:
            return None
        for ref in source.imports():
            if name in ref.names and ref.module in self._by_module:
                found = self._by_module[ref.module].get(name)
                if found is not None:
                    return ref.module, found
                # Re-exported by a package: follow its own import of the name once more.
                return self._resolve(ref.module, name) if ref.module != module else None
        return None

    def _open_methods(
        self, module: str, name: str, seen: frozenset[str] = frozenset()
    ) -> set[str]:
        """The abstract methods class ``name`` of ``module`` leaves unimplemented."""
        key = f"{module}.{name}"
        found = self._resolve(module, name)
        if found is None or key in seen:
            return set()
        home, node = found
        methods = _methods(node)
        open_ = {method for method, abstract in methods.items() if abstract}
        for base in node.bases:
            inherited = self._open_methods(home, base_name(base), seen | {key})
            open_ |= {method for method in inherited if method not in methods}
        return open_
