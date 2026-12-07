"""Every dotted path to an Omnia module still names something, wherever it is written.

The package restructure moves modules with ``git mv`` and rewrites their importers (CONVENTIONS,
"Package structure"). What a rewrite misses fails late, if ever: a lazy import inside a
function runs only when that function does, a ``monkeypatch.setattr("omnia.…")`` with
``raising=False`` patches nothing and the test still passes, and a user tool that imports a
moved module fails on the learner's machine (ADR-039). These tests resolve every such path
from the source, without running the code that holds it.
"""

from __future__ import annotations

import ast
import importlib
import re
from functools import cache
from pathlib import Path
from typing import Optional

import pytest

from tests.architecture.source_tree import ImportRef, ModuleFile, SourceTree
from tests.conftest import REPO_ROOT

#: The user-tool import surface (ADR-039). These paths never move.
USER_TOOL_SURFACE = (
    "omnia.core.components.config.base",
    "omnia.core.intelligence.speech.audio",
    "omnia.core.system.native_runtimes.audio_codec",
    "omnia.core.language.notes",
    "omnia.core.language.notes.text",
    "omnia.plugins.intelligence.smart_notes.config",
    "omnia.plugins.intelligence.smart_notes.engine",
    "omnia.plugins.intelligence.smart_notes.engine.generators",
    "omnia.plugins.intelligence.smart_notes.engine.rules",
    "omnia.plugins.intelligence.smart_notes.engine.interpolation",
    "omnia.plugins.intelligence.smart_notes.engine.markdown",
    "omnia.plugins.intelligence.smart_notes.engine.tools",
    "omnia.plugins.intelligence.smart_notes.engine.tools.base",
    "omnia.plugins.intelligence.smart_notes.engine.tools.registry",
    "omnia.plugins.intelligence.smart_notes.engine.tools.pipeline",
    "omnia.plugins.intelligence.smart_notes.toolbox",
)

#: Calls whose string arguments name an object by dotted path: ``monkeypatch.setattr``,
#: ``monkeypatch.setitem(sys.modules, …)``, ``mock.patch``, ``patch.dict``,
#: ``importlib.import_module``…
_PATH_TAKING_CALLS = frozenset(
    {
        "setattr",
        "delattr",
        "setitem",
        "delitem",
        "patch",
        "dict",
        "import_module",
        "__import__",
        "find_spec",
    }
)

#: A ``python`` block of a sample document, with or without words after ``python``.
_PYTHON_FENCE = re.compile(
    r"^(`{3,})python\b[^\n]*\n(.*?)^\1$", re.MULTILINE | re.DOTALL
)
_PYTHON_OPENER = re.compile(r"^`{3,}python\b", re.MULTILINE)
_SAMPLES = sorted(
    p.parent.name for p in (REPO_ROOT / "docs" / "samples").glob("*/sample.md")
)


@pytest.fixture(scope="module")
def tree() -> SourceTree:
    return SourceTree(REPO_ROOT)


class _PathResolver:
    """Answers whether a dotted path names a module, or a name a module binds."""

    def __init__(self, tree: SourceTree) -> None:
        self._tree = tree

    def module(self, dotted: str) -> Optional[ModuleFile]:
        return self._tree.modules.get(dotted)

    def import_problem(self, ref: ImportRef) -> str:
        """Why ``ref`` would fail to import, or ``""`` when it resolves."""
        module = self.module(ref.module)
        if module is None:
            return f"no module {ref.module}"
        missing = [name for name in ref.names if not self._binds(module, name)]
        return f"{ref.module} has no {', '.join(missing)}" if missing else ""

    def target_problem(self, dotted: str) -> str:
        """Why the dotted path ``module.attr.attr`` names nothing, or ``""``."""
        parts = dotted.split(".")
        for cut in range(len(parts), 0, -1):
            module = self.module(".".join(parts[:cut]))
            if module is None:
                continue
            chain = parts[cut:]
            if not chain or (len(chain) == 1 and self._binds(module, chain[0])):
                return ""
            return "" if self._has_chain(module.name, chain) else f"nothing at {dotted}"
        return f"no module under {dotted}"

    def _binds(self, module: ModuleFile, name: str) -> bool:
        if name == "*" or self.module(f"{module.name}.{name}") is not None:
            return True
        if name in module.bindings:
            return True
        return self._has_chain(module.name, [name])

    @staticmethod
    @cache
    def _loaded(dotted: str) -> object:
        return importlib.import_module(dotted)

    def _has_chain(self, dotted: str, chain: list[str]) -> bool:
        # Only reached for what the source does not show: a PEP 562 ``__getattr__``, or an
        # attribute of a class (``omnia.x.Class.method``). The test harness stubs Anki, so
        # every module a test patches imports here as it does in that test.
        try:
            target = self._loaded(dotted)
        except ImportError:
            return False
        for name in chain:
            if not hasattr(target, name):
                return False
            target = getattr(target, name)
        return True


def _omnia_refs(module: ModuleFile) -> list[ImportRef]:
    return [
        ref
        for ref in module.imports()
        if ref.module.partition(".")[0] in ("omnia", "tests", "scripts")
    ]


def _dotted_strings(module: ModuleFile) -> list[tuple[int, str]]:
    """``(line, path)`` of each ``"omnia.…"`` string a path-taking call is given.

    ``sys.modules["omnia.…"]`` counts too.
    """
    found: list[tuple[int, str]] = []
    for node in ast.walk(module.tree):
        if isinstance(node, ast.Call):
            func = node.func
            name = (
                func.attr
                if isinstance(func, ast.Attribute)
                else getattr(func, "id", "")
            )
            if name in _PATH_TAKING_CALLS:
                found.extend(
                    (node.lineno, arg.value)
                    for arg in [*node.args, *(k.value for k in node.keywords)]
                    if isinstance(arg, ast.Constant)
                    and isinstance(arg.value, str)
                    and arg.value.startswith("omnia.")
                )
        elif (
            isinstance(node, ast.Subscript)
            and ast.unparse(node.value) == "sys.modules"
            and isinstance(node.slice, ast.Constant)
            and str(node.slice.value).startswith("omnia.")
        ):
            found.append((node.lineno, node.slice.value))
    return found


def _tool_blocks(sample: str) -> list[ModuleFile]:
    """The ``python`` blocks of ``samples/<sample>/sample.md``, each read as a module."""
    path = REPO_ROOT / "docs" / "samples" / sample / "sample.md"
    document = path.read_text(encoding="utf-8")
    blocks = [
        ModuleFile("tool", path, m.group(2)) for m in _PYTHON_FENCE.finditer(document)
    ]
    assert len(blocks) == len(
        _PYTHON_OPENER.findall(document)
    ), f"unread block in {path}"
    return blocks


def _rel(module: ModuleFile) -> str:
    return module.path.relative_to(REPO_ROOT).as_posix()


class TestEveryOmniaPathResolves:
    """An import, a patch target or a user tool that names a moved module fails here."""

    def test_every_import_statement_resolves(self, tree):
        resolver = _PathResolver(tree)
        broken = [
            f"{_rel(module)}:{ref.line}: {problem}"
            for module in tree.modules.values()
            for ref in _omnia_refs(module)
            if (problem := resolver.import_problem(ref))
        ]

        assert broken == [], "imports that name nothing:\n" + "\n".join(broken)

    def test_every_patched_or_looked_up_path_resolves(self, tree):
        resolver = _PathResolver(tree)
        broken = [
            f"{_rel(module)}:{line}: {problem}"
            for module in tree.modules.values()
            for line, dotted in _dotted_strings(module)
            if (problem := resolver.target_problem(dotted))
        ]

        assert broken == [], "dotted strings that name nothing:\n" + "\n".join(broken)

    def test_the_user_tool_surface_is_where_adr_039_froze_it(self, tree):
        moved = [path for path in USER_TOOL_SURFACE if tree.modules.get(path) is None]

        assert moved == [], f"user tools import these paths (ADR-039): {moved}"

    def test_every_omnia_module_a_user_tool_may_import_exists(self, tree):
        from omnia.plugins.intelligence.smart_notes.toolbox.user.guard import (
            ImportGuard,
        )

        allowed = sorted(
            m for m in ImportGuard.ALLOWED_MODULES if m.startswith("omnia")
        )
        missing = [path for path in allowed if tree.modules.get(path) is None]

        assert allowed, "the allowlist names no omnia module; is this test reading it?"
        assert missing == []

    def test_the_tool_authors_example_imports_resolve(self, tree):
        from omnia.plugins.intelligence.smart_notes.authoring import tool_author

        example = ModuleFile(
            "example", Path(tool_author.__file__), tool_author._EXAMPLE
        )
        resolver = _PathResolver(tree)
        problems = [resolver.import_problem(ref) for ref in _omnia_refs(example)]

        assert _omnia_refs(example), "the example imports nothing from omnia"
        assert [p for p in problems if p] == []

    @pytest.mark.parametrize("sample", _SAMPLES)
    def test_the_tools_a_sample_ships_import_what_exists(self, tree, sample):
        resolver = _PathResolver(tree)
        problems = [
            resolver.import_problem(ref)
            for block in _tool_blocks(sample)
            for ref in _omnia_refs(block)
        ]

        assert [p for p in problems if p] == []

    def test_the_shipped_tools_are_read_at_all(self):
        """The check above passes on a sample with no tools; at least one sample has some."""
        refs = [
            ref
            for sample in _SAMPLES
            for block in _tool_blocks(sample)
            for ref in _omnia_refs(block)
        ]

        assert refs, "no python block of any sample imports omnia; is the fence read?"


def _legacy_table() -> dict[str, str]:
    from omnia.plugins.intelligence.smart_notes.toolbox.imports.table import (
        LEGACY_PATHS,
    )

    return LEGACY_PATHS


def _spelled_paths(text: str, paths) -> list[str]:
    found = []
    for path in paths:
        if re.search(rf"(?<![\w.]){re.escape(path)}(?![\w])", text):
            found.append(path)
    return found


class TestTheLegacyPathTable:
    """ADR-078: the user-tool surface moved once; ``LEGACY_PATHS`` is that move, exactly."""

    def test_every_new_path_exists_and_no_legacy_path_does(self, tree):
        table = _legacy_table()
        missing = sorted(new for new in table.values() if new not in tree.modules)
        still_there = sorted(old for old in table if old in tree.modules)

        assert missing == []
        assert still_there == []

    def test_no_new_path_starts_with_a_legacy_one(self):
        table = _legacy_table()
        chained = [
            (old, new)
            for new in table.values()
            for old in table
            if new == old or new.startswith(old + ".")
        ]

        assert chained == [], "a rewritten tool would be rewritten again"

    def test_nothing_shipped_still_spells_a_legacy_path(self):
        table = _legacy_table()
        skipped = {
            # The table itself, and the two places that document/pin it against the same
            # legacy paths on purpose: the rewriter's own worked example, and the frozen
            # ADR-078 allowlist surface its test resolves every name of.
            "src/omnia/plugins/intelligence/smart_notes/toolbox/imports/table.py",
            "src/omnia/plugins/intelligence/smart_notes/toolbox/imports/rewriter.py",
            "tests/plugins/intelligence/smart_notes/toolbox/imports/old_surface.py",
            "tests/plugins/intelligence/smart_notes/toolbox/imports/test_legacy_surface.py",
        }
        roots = [REPO_ROOT / "src", REPO_ROOT / "tests", REPO_ROOT / "scripts"]
        files = [p for root in roots for p in root.rglob("*.py")]
        files += list((REPO_ROOT / "docs" / "samples").glob("*/sample.md"))
        found = {
            rel: paths
            for path in files
            if (rel := path.relative_to(REPO_ROOT).as_posix()) not in skipped
            and "__pycache__" not in path.parts
            and (paths := _spelled_paths(path.read_text(encoding="utf-8"), table))
        }

        assert found == {}

    def test_the_shipped_tools_and_the_example_need_no_rewrite(self):
        from omnia.plugins.intelligence.smart_notes.authoring import tool_author
        from omnia.plugins.intelligence.smart_notes.toolbox.imports import (
            ImportRewriter,
        )

        rewriter = ImportRewriter()
        sources = [tool_author._EXAMPLE] + [
            block.source for sample in _SAMPLES for block in _tool_blocks(sample)
        ]

        assert [s for s in sources if rewriter.rewrite(s).changed] == []

    def test_a_tool_written_against_every_legacy_path_loads_after_the_rewrite(
        self, tree
    ):
        from omnia.plugins.intelligence.smart_notes.toolbox.imports import (
            ImportRewriter,
        )
        from omnia.plugins.intelligence.smart_notes.toolbox.imports.table import (
            RENAMED_NAMES,
        )

        legacy = "\n".join(
            [f"import {old}" for old in _legacy_table()]
            + [f"from {module} import {name}" for module, name in RENAMED_NAMES]
        )
        rewritten = ImportRewriter().rewrite(legacy)
        resolver = _PathResolver(tree)
        tool = ModuleFile("tool", REPO_ROOT / "tool.py", rewritten.text)
        problems = [resolver.import_problem(ref) for ref in _omnia_refs(tool)]

        assert rewritten.error == ""
        assert [p for p in problems if p] == []
