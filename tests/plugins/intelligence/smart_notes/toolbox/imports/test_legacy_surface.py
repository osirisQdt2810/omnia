"""ADR-078's whole promise, pinned: every name a tool could once legally import still resolves.

:data:`~.old_surface.OLD_SURFACE` is the ``c562ca6f`` ``ImportGuard.ALLOWED_MODULES`` surface,
frozen. A name on it was legal in a tool a learner wrote and had reviewed before the move;
:class:`~omnia.plugins.intelligence.smart_notes.toolbox.imports.rewriter.ImportRewriter`
promises it still resolves after. This walks the whole surface, in the two spellings a tool can
reach a module's name by, and asserts each one still does — the check that found the rewriter
dropping three of them (round 3): a renamed name reached through an alias
(``import omnia.core.audio as a`` then ``a.AudioSidecar``, since the rewriter cannot make the
alias itself follow a name to a different module than its own import moved to), and two plain
``from … import name`` spellings where the destination module re-exported the name under a new
one (ADR-078's own ``RENAMED_NAMES`` table is the fix for both shapes).
"""

from __future__ import annotations

import ast

import pytest

from omnia.plugins.intelligence.smart_notes.toolbox.imports.rewriter import (
    ImportRewriter,
)
from tests.architecture.source_tree import SourceTree
from tests.architecture.test_import_paths import _PathResolver
from tests.conftest import REPO_ROOT
from tests.plugins.intelligence.smart_notes.toolbox.imports.old_surface import (
    OLD_SURFACE,
)

#: ``(module, name)`` for every name :data:`OLD_SURFACE` lists.
_PAIRS = [(module, name) for module, names in OLD_SURFACE.items() for name in names]


@pytest.fixture(scope="module")
def rewriter() -> ImportRewriter:
    return ImportRewriter()


@pytest.fixture(scope="module")
def resolver() -> _PathResolver:
    return _PathResolver(SourceTree(REPO_ROOT))


def _from_import_target(rewriter: ImportRewriter, module: str, name: str) -> str:
    """The ``module.name`` a ``from module import name`` tool statement resolves to now."""
    result = rewriter.rewrite(f"from {module} import {name}\n")
    (node,) = ast.parse(result.text).body
    assert isinstance(node, ast.ImportFrom)
    return f"{node.module}.{node.names[0].name}"


def _aliased_chain_target(rewriter: ImportRewriter, module: str, name: str) -> str:
    """The ``module.name`` an ``import module as m`` tool's ``m.name`` chain resolves to now."""
    result = rewriter.rewrite(f"import {module} as m\n\nm.{name}\n")
    import_node, expr_node = ast.parse(result.text).body
    assert isinstance(import_node, ast.Import)
    bound_module = import_node.names[0].name
    chain = ast.unparse(expr_node.value)
    root, sep, rest = chain.partition(".")
    return f"{bound_module}{sep}{rest}" if root == "m" else chain


class TestTheWholeLegacySurfaceStillResolves:
    """ADR-078: a name legal on the ``c562ca6f`` allowlist must resolve after every move."""

    @pytest.mark.parametrize(("module", "name"), _PAIRS)
    def test_a_plain_from_import_resolves(self, rewriter, resolver, module, name):
        target = _from_import_target(rewriter, module, name)

        assert not resolver.target_problem(target), target

    @pytest.mark.parametrize(("module", "name"), _PAIRS)
    def test_a_dotted_chain_through_an_alias_resolves(
        self, rewriter, resolver, module, name
    ):
        target = _aliased_chain_target(rewriter, module, name)

        assert not resolver.target_problem(target), target

    def test_the_surface_is_not_empty(self):
        """The checks above pass on an empty surface too; it must carry real pairs."""
        assert len(_PAIRS) > 400, "the historical surface looks truncated"
