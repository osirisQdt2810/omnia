"""A container package's ``__init__`` holds its docstring and nothing else (R2).

A container groups packages and holds no module of its own: the ``core`` groups, the gui root,
each gui section and ``gui/shell``, and the grading section's ``settings``. An import there would
run on every import below it: ``import omnia.gui.reviewing.auto_flip`` (an asset anchor a
plugin loads) would pull in Qt, and a re-export from one ``core`` group would recreate the cycle
``core/system/network`` keeps lazy. So the ``__init__`` says what the group is for, and that is
all.
"""

from __future__ import annotations

import ast

import pytest

from tests.architecture import layout_ratchet
from tests.architecture.source_tree import ModuleFile, SourceTree
from tests.conftest import REPO_ROOT

#: The packages that only group other packages.
CONTAINERS = frozenset(
    {
        "omnia.core.components",
        "omnia.core.language",
        "omnia.core.system",
        "omnia.core.intelligence",
        "omnia.core.intelligence.speech",
        "omnia.gui",
        "omnia.gui.shell",
        "omnia.gui.reviewing",
        "omnia.gui.grading",
        "omnia.gui.grading.settings",
        "omnia.gui.editing",
        "omnia.gui.intelligence",
        "omnia.gui.progress",
        "omnia.gui.samples",
        "omnia.gui.general",
        "omnia.plugins.grading.settings",
    }
)


@pytest.fixture(scope="module")
def tree() -> SourceTree:
    return SourceTree(REPO_ROOT)


def docstring_only(module: ModuleFile) -> bool:
    body = module.tree.body
    return (
        len(body) == 1
        and isinstance(body[0], ast.Expr)
        and isinstance(body[0].value, ast.Constant)
        and isinstance(body[0].value.value, str)
    )


def container_offenders(tree: SourceTree) -> set[str]:
    """R2: containers that are missing, hold a module, or run code in their ``__init__``."""
    found = set()
    for name in CONTAINERS:
        module = tree.modules.get(name)
        if module is None:
            found.add(f"{name}:missing")
            continue
        if not docstring_only(module):
            found.add(f"{name}:code")
        if tree.own_modules(module):
            found.add(f"{name}:modules")
    return found


class TestContainers:
    def test_every_container_is_a_docstring_over_packages(self, tree):
        layout_ratchet.check("R2", container_offenders(tree))


class TestTheRuleBites:
    def test_code_in_a_container_init_is_found(self):
        fresh = SourceTree(REPO_ROOT)
        fresh.modules["omnia.gui.shell"] = ModuleFile(
            "omnia.gui.shell",
            REPO_ROOT / "fake" / "__init__.py",
            source='"""Doc."""\nimport aqt\n',
        )
        assert "omnia.gui.shell:code" in container_offenders(fresh)
