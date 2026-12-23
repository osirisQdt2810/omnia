"""The grading features meet only through core's seams (ADR-094, ADR-019).

Answer Grading, Voice Answer, Memory Stages and Overdue Guard each own their scale. They share a
card's grade only through the ease pipeline (graders, rules, the declared adjustments) and the
core answer events, never by naming each other:

1. no string in one of them is another's id, or one of its ``omnia:<id>:`` messages;
2. only Grading Status hands the learner's order to the pipeline (``set_order_overrides``);
3. Memory Stages registers no grader and no rule: it grades nothing. What its questions give
   or ask is declared as penalties and rewards the graders apply (ADR-112);
4. nothing under ``core/reviewer`` names a plugin.

Docstrings and comments may name a feature: they explain; a string constant is what runs.
"""

from __future__ import annotations

import ast
from pathlib import Path

import pytest

from tests.conftest import SRC_ROOT

_PLUGINS = SRC_ROOT / "omnia" / "plugins"
#: The four, by id, and where each lives.
GRADING = {
    "answer_grading": _PLUGINS / "grading" / "answer_grading",
    "voice_answer": _PLUGINS / "reviewing" / "voice_answer",
    "memory_stage": _PLUGINS / "reviewing" / "memory_stage",
    "overdue_guard": _PLUGINS / "grading" / "overdue_guard",
}
_ORDER_OWNER = _PLUGINS / "grading" / "settings" / "grading_status"


def _files(root: Path) -> list[Path]:
    return sorted(p for p in root.rglob("*.py") if "__pycache__" not in p.parts)


def _docstrings(tree: ast.AST) -> set[int]:
    found = set()
    for node in ast.walk(tree):
        body = getattr(node, "body", None)
        if isinstance(body, list) and body:
            first = body[0]
            if isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant):
                found.add(id(first.value))
    return found


def _strings(path: Path) -> list[tuple[int, str]]:
    """Every string constant of ``path`` but its docstrings, with its line."""
    tree = ast.parse(path.read_text(encoding="utf-8"))
    skip = _docstrings(tree)
    return [
        (node.lineno, node.value)
        for node in ast.walk(tree)
        if isinstance(node, ast.Constant)
        and isinstance(node.value, str)
        and id(node) not in skip
    ]


def _calls(path: Path, names: set[str]) -> list[tuple[int, str]]:
    """Every call of an attribute named in ``names`` (``x.add_transformer(...)``)."""
    tree = ast.parse(path.read_text(encoding="utf-8"))
    return [
        (node.lineno, node.func.attr)
        for node in ast.walk(tree)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and node.func.attr in names
    ]


def _registered_ids() -> set[str]:
    import omnia.plugins  # noqa: F401 - registers every component
    from omnia.core.registry import get_registered

    return set(get_registered())


class TestTheGradingFeaturesNameNoOther:
    @pytest.mark.parametrize("owner", sorted(GRADING))
    def test_no_string_is_another_ones_id_or_message(self, owner):
        others = [pid for pid in GRADING if pid != owner]
        found = [
            f"{path.relative_to(SRC_ROOT)}:{line}: {value!r}"
            for path in _files(GRADING[owner])
            for line, value in _strings(path)
            if value in others or any(value.startswith(f"omnia:{o}:") for o in others)
        ]

        assert found == []


class TestTheOrderIsGradingStatus:
    def test_only_grading_status_hands_the_order_over(self):
        found = [
            f"{path.relative_to(SRC_ROOT)}:{line}"
            for path in _files(_PLUGINS)
            if not path.is_relative_to(_ORDER_OWNER)
            for line, _name in _calls(path, {"set_order_overrides"})
        ]

        assert found == []


class TestMemoryStagesGradesNothing:
    def test_it_registers_no_transformer_and_no_describer(self):
        found = [
            f"{path.relative_to(SRC_ROOT)}:{line}: {name}"
            for path in _files(GRADING["memory_stage"])
            for line, name in _calls(path, {"add_describer", "add_transformer"})
        ]

        assert found == []


class TestTheCoreReviewerNamesNoPlugin:
    def test_no_string_is_a_plugin_id(self):
        ids = _registered_ids()
        found = [
            f"{path.relative_to(SRC_ROOT)}:{line}: {value!r}"
            for path in _files(SRC_ROOT / "omnia" / "core" / "reviewer")
            for line, value in _strings(path)
            if value in ids
        ]

        assert found == []
