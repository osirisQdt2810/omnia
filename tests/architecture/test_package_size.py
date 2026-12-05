"""A package holds at most seven modules of its own (CONVENTIONS, "Package structure").

Past that, it is split into subpackages named after a responsibility. The packages that were
already over the limit when the rule was written are listed in :data:`OVER_LIMIT` with their
count. It is a ratchet: a listed package may not grow, and when one shrinks its entry must
follow it down (or go, once the package is within the limit). The restructure emptied it: no
package is over the limit, and none may be.

A wide package — :data:`WIDE_PACKAGE` own modules or more — names every one of them in its
``__init__`` docstring as an inline literal: alone, with ``.py``, or with the name it holds
(``sidebar.Sidebar``). That is the cohesion review made mechanical: a module cannot join a
crowded package without a line saying what it is for, read beside its siblings'.
"""

from __future__ import annotations

import ast
import re

import pytest

from tests.architecture.source_tree import SourceTree
from tests.conftest import REPO_ROOT

MAX_OWN_MODULES = 7
#: From this many own modules on, a package's docstring names each of them.
WIDE_PACKAGE = 5

#: ``{package: own modules}`` of the packages over the limit. Only ever shrinks.
OVER_LIMIT: dict[str, int] = {}


@pytest.fixture(scope="module")
def tree() -> SourceTree:
    return SourceTree(REPO_ROOT)


@pytest.fixture(scope="module")
def sizes(tree) -> dict[str, int]:
    return {
        package.name: len(tree.own_modules(package))
        for package in tree.packages("omnia")
    }


class TestPackageSize:
    def test_no_package_outgrows_the_limit(self, sizes):
        over = {
            name: count
            for name, count in sizes.items()
            if count > OVER_LIMIT.get(name, MAX_OWN_MODULES)
        }

        assert over == {}, f"split these before adding to them: {over}"

    def test_the_ratchet_follows_every_package_that_shrank(self, sizes):
        stale = {
            name: sizes.get(name)
            for name, count in OVER_LIMIT.items()
            if sizes.get(name) != count or count <= MAX_OWN_MODULES
        }

        assert stale == {}, (
            "set these OVER_LIMIT entries to the package's size now, or drop them once it "
            f"holds {MAX_OWN_MODULES} or fewer (None: the package is gone): {stale}"
        )


class TestWidePackagesListTheirModules:
    def test_every_own_module_is_named_in_the_package_docstring(self, tree):
        unnamed: dict[str, list[str]] = {}
        for package in tree.packages("omnia"):
            own = tree.own_modules(package)
            if len(own) < WIDE_PACKAGE:
                continue
            doc = ast.get_docstring(package.tree) or ""
            missing = [
                stem
                for stem in sorted(m.name.rpartition(".")[2] for m in own)
                if not re.search(rf"``{stem}(\.py|\.\w+)?``", doc)
            ]
            if missing:
                unnamed[package.name] = missing

        assert unnamed == {}, (
            "name each module in its package's __init__ docstring, with what it is for: "
            f"{unnamed}"
        )

    def test_the_rule_has_packages_to_check(self, tree):
        # Guards against the check above passing vacuously if own_modules breaks.
        wide = [
            p
            for p in tree.packages("omnia")
            if len(tree.own_modules(p)) >= WIDE_PACKAGE
        ]
        assert len(wide) >= 20
