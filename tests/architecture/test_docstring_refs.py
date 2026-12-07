"""Every ``:class:``/``:func:``/``:mod:``/``:meth:`` docstring reference into ``omnia`` resolves.

A reference is Python-style relative (the convention this repo's docstrings already follow,
pinned by `tests.architecture.test_import_paths`): ``N`` leading dots count exactly as a
relative import's ``level`` would from the module the docstring sits in — one dot is the
module's own package, two its parent, three its grandparent. A package move rewrites an import
(something runs it) far more reliably than a docstring reference (nothing does), so these rot
silently. This walks every module/class/function docstring under ``src/omnia``, resolves each
reference written with a full ``omnia.`` path — absolute, or relative with at least one leading
dot — the same way an import would, and asserts it names something real: importing the module
under the test stubs and checking the attribute exists, reusing
:class:`tests.architecture.test_import_paths._PathResolver`.

Out of scope on purpose: a bare reference with no leading dot and no ``omnia.`` prefix
(``:class:`Card``` naming a stdlib/third-party type, or a name the surrounding module already
imports) — those are not a dotted path a move could leave dangling.
"""

from __future__ import annotations

import ast
import re

import pytest

from tests.architecture.source_tree import ModuleFile, SourceTree
from tests.architecture.test_import_paths import _PathResolver
from tests.conftest import REPO_ROOT

#: A role target: an optional ``~`` (display-shortening hint, ignored), then any run of
#: non-backtick, non-space characters (dots and word characters in every target this repo
#: writes).
_ROLE = re.compile(r":(?:class|func|mod|meth):`~?([^`\s]+)`")


@pytest.fixture(scope="module")
def tree() -> SourceTree:
    return SourceTree(REPO_ROOT)


def _docstrings(module: ModuleFile) -> list[tuple[int, str]]:
    """Every module/class/function docstring in ``module``, with its line number."""
    found: list[tuple[int, str]] = []
    for node in ast.walk(module.tree):
        if isinstance(
            node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)
        ):
            doc = ast.get_docstring(node)
            if doc:
                found.append((node.body[0].lineno, doc))
    return found


def _absolute(package: str, target: str) -> str:
    """``target`` resolved against ``package`` the way a relative import's ``level`` would.

    One leading dot is ``package`` itself, two its parent — mirrored from
    :meth:`ModuleFile._absolute`, the same rule this repo's own imports resolve by.
    """
    rest = target.lstrip(".")
    dots = len(target) - len(rest)
    if not dots:
        return target
    base = package.split(".")
    base = base[: len(base) - (dots - 1)]
    return ".".join([*base, rest] if rest else base)


def _refs(tree: SourceTree) -> list[tuple[ModuleFile, int, str]]:
    """``(module, line, dotted)`` of every in-scope cross-reference under ``omnia``."""
    found: list[tuple[ModuleFile, int, str]] = []
    for module in tree.under("omnia"):
        for start_line, doc in _docstrings(module):
            for match in _ROLE.finditer(doc):
                target = match.group(1)
                if target.startswith(".") or target.startswith("omnia."):
                    line = start_line + doc.count("\n", 0, match.start())
                    found.append((module, line, _absolute(module.package, target)))
    return found


def _rel(module: ModuleFile) -> str:
    return module.path.relative_to(REPO_ROOT).as_posix()


class TestEveryDocstringCrossReferenceResolves:
    """A ``:class:``/``:func:``/``:mod:``/``:meth:`` target a move left behind fails here."""

    def test_every_reference_names_something_real(self, tree):
        resolver = _PathResolver(tree)
        broken = [
            f"{_rel(module)}:{line}: {dotted} ({problem})"
            for module, line, dotted in _refs(tree)
            if (problem := resolver.target_problem(dotted))
        ]

        assert broken == [], "dangling cross-references:\n" + "\n".join(broken)

    def test_the_walk_finds_references(self, tree):
        """The check above passes on an empty walk too; the tree must carry some."""
        assert _refs(
            tree
        ), "no in-scope cross-reference found; is the regex reading docstrings?"
