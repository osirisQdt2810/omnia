"""A static index of the repo's Python modules, read for the architecture guards.

The guards ask questions a moved module must keep answering: does every import still name a
module that exists, does ``core`` import a plugin, how many modules does a package hold. This
index reads the source with :mod:`ast` and never imports it, so a module that needs a real Anki
(or a runtime venv's engine) is checked like any other.

:class:`SourceTree` maps every dotted name under ``src/omnia`` (``omnia.*``), ``tests/``
(``tests.*``) and ``scripts/`` (``scripts.*``) to a :class:`ModuleFile`, which knows its imports
and the names it binds at module level. ``scripts/`` is indexed so a moved path that the
packaging, evaluation or guide-shot tools import fails the import checks too.
"""

from __future__ import annotations

import ast
from collections.abc import Iterator
from dataclasses import dataclass
from functools import cached_property
from pathlib import Path
from typing import Optional


@dataclass(frozen=True)
class ImportRef:
    """One ``import`` or ``from … import`` statement, with relative imports made absolute.

    Attributes:
        module: The dotted module the statement imports (``from a.b import c`` → ``a.b``).
        names: For a ``from`` import, the imported names; empty for a plain ``import``.
        line: The statement's line number.
        lazy: The statement sits in a function body, so it runs only when that function does.
        type_checking: The statement sits under ``if TYPE_CHECKING:`` and never runs.
    """

    module: str
    names: tuple[str, ...]
    line: int
    lazy: bool
    type_checking: bool

    @property
    def runs_at_load(self) -> bool:
        """Whether importing the module that holds this statement executes it."""
        return not (self.lazy or self.type_checking)


class ModuleFile:
    """One ``.py`` file under its dotted name, parsed on first use.

    ``source`` stands in for the file when the code is not one: a user tool inside a sample
    document, or the example the tool author shows the model.
    """

    def __init__(self, name: str, path: Path, source: Optional[str] = None) -> None:
        self.name = name
        self.path = path
        self._source = source

    @property
    def is_package(self) -> bool:
        return self.path.name == "__init__.py"

    @property
    def package(self) -> str:
        """The package a relative import in this file starts from."""
        return self.name if self.is_package else self.name.rpartition(".")[0]

    @cached_property
    def source(self) -> str:
        if self._source is not None:
            return self._source
        return self.path.read_text(encoding="utf-8")

    @cached_property
    def tree(self) -> ast.Module:
        return ast.parse(self.source, filename=str(self.path))

    def imports(self) -> list[ImportRef]:
        """Every import statement in the file, at any depth."""
        found: list[ImportRef] = []
        self._collect(self.tree, found, lazy=False, type_checking=False)
        return found

    @cached_property
    def bindings(self) -> frozenset[str]:
        """The names the module binds when it is imported (not those of its functions)."""
        names: set[str] = set()
        _bind_block(self.tree.body, names)
        return frozenset(names)

    def _collect(
        self, node: ast.AST, found: list[ImportRef], *, lazy: bool, type_checking: bool
    ) -> None:
        for child in ast.iter_child_nodes(node):
            if isinstance(child, ast.Import):
                for alias in child.names:
                    found.append(
                        ImportRef(alias.name, (), child.lineno, lazy, type_checking)
                    )
            elif isinstance(child, ast.ImportFrom):
                names = tuple(alias.name for alias in child.names)
                found.append(
                    ImportRef(
                        self._absolute(child), names, child.lineno, lazy, type_checking
                    )
                )
            elif isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)):
                self._collect(child, found, lazy=True, type_checking=type_checking)
            elif isinstance(child, ast.If) and _is_type_checking(child.test):
                for stmt in child.body:
                    self._collect_one(stmt, found, lazy=lazy, type_checking=True)
                for stmt in child.orelse:
                    self._collect_one(
                        stmt, found, lazy=lazy, type_checking=type_checking
                    )
            else:
                self._collect(child, found, lazy=lazy, type_checking=type_checking)

    def _collect_one(
        self, stmt: ast.stmt, found: list[ImportRef], *, lazy: bool, type_checking: bool
    ) -> None:
        holder = ast.Module(body=[stmt], type_ignores=[])
        self._collect(holder, found, lazy=lazy, type_checking=type_checking)

    def _absolute(self, node: ast.ImportFrom) -> str:
        if not node.level:
            return node.module or ""
        base = self.package.split(".")
        base = base[: len(base) - (node.level - 1)]
        return ".".join([*base, node.module] if node.module else base)


def _is_type_checking(test: ast.expr) -> bool:
    if isinstance(test, ast.Name):
        return test.id == "TYPE_CHECKING"
    return isinstance(test, ast.Attribute) and test.attr == "TYPE_CHECKING"


def _bind_block(body: list[ast.stmt], names: set[str]) -> None:
    """Add the names ``body`` binds at its own level, entering blocks but not scopes."""
    for stmt in body:
        if isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            names.add(stmt.name)
        elif isinstance(stmt, ast.Import):
            for alias in stmt.names:
                names.add(alias.asname or alias.name.partition(".")[0])
        elif isinstance(stmt, ast.ImportFrom):
            names.update(alias.asname or alias.name for alias in stmt.names)
        elif isinstance(stmt, (ast.Assign, ast.AnnAssign, ast.AugAssign)):
            targets = stmt.targets if isinstance(stmt, ast.Assign) else [stmt.target]
            for target in targets:
                names.update(n.id for n in ast.walk(target) if isinstance(n, ast.Name))
        else:
            for block in ("body", "orelse", "finalbody"):
                _bind_block(getattr(stmt, block, []), names)
            for handler in getattr(stmt, "handlers", []):
                _bind_block(handler.body, names)


class SourceTree:
    """Every module under ``src/omnia``, ``tests/`` and ``scripts/``, by dotted name."""

    #: Test folders run by path as scripts, not collected and not packages.
    SCRIPT_FOLDERS = ("smoke", "benchmarks")

    def __init__(self, repo_root: Path) -> None:
        self.repo_root = repo_root
        self.src_root = repo_root / "src"
        self.tests_root = repo_root / "tests"
        self.scripts_root = repo_root / "scripts"

    @cached_property
    def modules(self) -> dict[str, ModuleFile]:
        index: dict[str, ModuleFile] = {}
        for root, top in (
            (self.src_root, self.src_root / "omnia"),
            (self.repo_root, self.tests_root),
            (self.repo_root, self.scripts_root),
        ):
            for path in sorted(top.rglob("*.py")):
                if "__pycache__" in path.parts:
                    continue
                parts = list(path.relative_to(root).with_suffix("").parts)
                if parts[-1] == "__init__":
                    parts.pop()
                index[".".join(parts)] = ModuleFile(".".join(parts), path)
        return index

    def under(self, package: str) -> Iterator[ModuleFile]:
        """The modules of ``package`` and of every package below it."""
        for name, module in self.modules.items():
            if name == package or name.startswith(package + "."):
                yield module

    def collected_tests(self) -> Iterator[ModuleFile]:
        """The test tree pytest imports: everything under ``tests`` but the script folders."""
        scripts = tuple(f"tests.{folder}" for folder in self.SCRIPT_FOLDERS)
        inside = tuple(f"{folder}." for folder in scripts)
        for module in self.under("tests"):
            if not (module.name in scripts or module.name.startswith(inside)):
                yield module

    def packages(self, top: str) -> Iterator[ModuleFile]:
        """The ``__init__`` modules under ``top``."""
        return (m for m in self.under(top) if m.is_package)

    def own_modules(self, package: ModuleFile) -> list[ModuleFile]:
        """The modules that sit directly in ``package``'s folder (not its ``__init__``)."""
        prefix = package.name + "."
        return [
            m
            for name, m in self.modules.items()
            if name.startswith(prefix)
            and "." not in name[len(prefix) :]
            and not m.is_package
        ]
