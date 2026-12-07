"""Every docstring reference into ``omnia`` resolves: a Sphinx role, or a plain ``literal``.

A reference is Python-style relative (the convention this repo's docstrings already follow,
pinned by `tests.architecture.test_import_paths`): ``N`` leading dots count exactly as a
relative import's ``level`` would from the module the docstring sits in — one dot is the
module's own package, two its parent, three its grandparent. A package move rewrites an import
(something runs it) far more reliably than a docstring reference (nothing does), so these rot
silently. This walks every module/class/function docstring under ``src/omnia`` and checks two
reference shapes:

* A ``:class:``/``:func:``/``:mod:``/``:meth:``/``:data:``/``:attr:`` role, target written with
  a full ``omnia.`` path — absolute, or relative with at least one leading dot — resolved the
  same way an import would and checked by importing the module under the test stubs and
  checking the attribute exists, reusing :class:`tests.architecture.test_import_paths._PathResolver`.
* A plain ``` ``literal`` ``` that reads as a dotted module (``core.``/``gui.``/``plugins.``) or
  a repo path to a module (at least three segments, so a bare filename mentioned in passing —
  ``` ``config.py`` ``` — is never mistaken for one): checked against the real tree the same
  way, a path matched by suffix since this style is written at any depth, not just from
  ``src/omnia``.

Out of scope on purpose: a bare role reference with no leading dot and no ``omnia.`` prefix
(``:class:`Card``` naming a stdlib/third-party type, or a name the surrounding module already
imports), and a literal that is neither shape (a one-word filename, a non-Python asset) — those
are not a dotted path a move could leave dangling.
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
_ROLE = re.compile(r":(?:class|func|mod|meth|data|attr):`~?([^`\s]+)`")
#: A plain double-backtick literal, not preceded by a role (the role regex above already reads
#: those as single-backtick targets).
_LITERAL = re.compile(r"``([^`]+)``")
#: A literal that reads as a dotted omnia module path.
_DOTTED_LITERAL = re.compile(r"(?:core|gui|plugins)\.[\w.]+")
#: A literal that reads as a repo path to a module under ``core``/``gui``/``plugins`` (never
#: ``scripts``/``tests``, which this test does not index, nor a third-party path such as
#: ``aqt/...``), at least three segments deep so a bare filename mentioned in passing —
#: ``` ``config.py`` ``` — is never mistaken for one.
_PATH_LITERAL = re.compile(r"(?:core|gui|plugins)(?:/\w+){2,}\.py")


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
    """``(module, line, dotted)`` of every in-scope role cross-reference under ``omnia``."""
    found: list[tuple[ModuleFile, int, str]] = []
    for module in tree.under("omnia"):
        for start_line, doc in _docstrings(module):
            for match in _ROLE.finditer(doc):
                target = match.group(1)
                if target.startswith(".") or target.startswith("omnia."):
                    line = start_line + doc.count("\n", 0, match.start())
                    found.append((module, line, _absolute(module.package, target)))
    return found


def _literal_refs(tree: SourceTree) -> list[tuple[ModuleFile, int, str]]:
    """``(module, line, literal)`` of every in-scope ``literal`` path/dotted reference."""
    found: list[tuple[ModuleFile, int, str]] = []
    for module in tree.under("omnia"):
        for start_line, doc in _docstrings(module):
            for match in _LITERAL.finditer(doc):
                token = match.group(1)
                if _DOTTED_LITERAL.fullmatch(token) or _PATH_LITERAL.fullmatch(token):
                    line = start_line + doc.count("\n", 0, match.start())
                    found.append((module, line, token))
    return found


def _real_paths(tree: SourceTree) -> frozenset[str]:
    """Every file under ``src/omnia``, as its path relative to that root (POSIX)."""
    root = REPO_ROOT / "src" / "omnia"
    return frozenset(
        module.path.relative_to(root).as_posix() for module in tree.under("omnia")
    )


def _literal_problem(token: str, paths: frozenset[str], resolver: _PathResolver) -> str:
    if _DOTTED_LITERAL.fullmatch(token):
        return resolver.target_problem(f"omnia.{token}")
    if any(path == token or path.endswith(f"/{token}") for path in paths):
        return ""
    return f"no file under src/omnia ends with {token}"


def _rel(module: ModuleFile) -> str:
    return module.path.relative_to(REPO_ROOT).as_posix()


class TestEveryDocstringCrossReferenceResolves:
    """A ``:class:``/``:func:``/``:mod:``/``:meth:``/``:data:``/``:attr:`` target a move left behind fails here."""

    def test_every_reference_names_something_real(self, tree):
        resolver = _PathResolver(tree)
        broken = [
            f"{_rel(module)}:{line}: {dotted} ({problem})"
            for module, line, dotted in _refs(tree)
            if (problem := resolver.target_problem(dotted))
        ]

        assert broken == [], "dangling cross-references:\n" + "\n".join(broken)

    def test_every_literal_reference_names_something_real(self, tree):
        resolver = _PathResolver(tree)
        paths = _real_paths(tree)
        broken = [
            f"{_rel(module)}:{line}: {token} ({problem})"
            for module, line, token in _literal_refs(tree)
            if (problem := _literal_problem(token, paths, resolver))
        ]

        assert broken == [], "dangling literal references:\n" + "\n".join(broken)

    def test_the_walk_finds_references(self, tree):
        """The check above passes on an empty walk too; the tree must carry some."""
        assert _refs(
            tree
        ), "no in-scope cross-reference found; is the regex reading docstrings?"

    def test_the_walk_finds_literal_references(self, tree):
        """The literal check above passes on an empty walk too; the tree must carry some."""
        assert _literal_refs(
            tree
        ), "no in-scope literal reference found; is the regex reading docstrings?"
