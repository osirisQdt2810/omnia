"""A pair handed to another pair must stay a pair (ADR-032).

``Text.format`` fills each half from each argument's own half. Resolving an argument first —
``tr(x)``, ``t(...)`` or ``message_of(exc)`` — writes ONE language into BOTH halves, so the English
half (what logs and the clippers' loopback replies read) ends up carrying Vietnamese. The
completeness test cannot see this: the pair exists, it is just flattened too early.
"""

from __future__ import annotations

import ast
from pathlib import Path

SRC = Path(__file__).resolve().parents[2] / "src" / "omnia"
EARLY = {"tr", "t", "message_of"}


def _is_text_call(node: ast.AST) -> bool:
    return (
        isinstance(node, ast.Call)
        and isinstance(node.func, ast.Name)
        and node.func.id == "Text"
    )


def _early_args(call: ast.Call) -> list[ast.AST]:
    args = list(call.args) + [k.value for k in call.keywords]
    return [
        a
        for a in args
        if isinstance(a, ast.Call)
        and isinstance(a.func, ast.Name)
        and a.func.id in EARLY
    ]


def _findings() -> list[str]:
    found = []
    for path in sorted(SRC.rglob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if (
                isinstance(node, ast.Call)
                and isinstance(node.func, ast.Attribute)
                and node.func.attr == "format"
                and _is_text_call(node.func.value)
            ):
                for arg in _early_args(node):
                    found.append(f"{path.relative_to(SRC)}:{arg.lineno}")
    return found


class TestPairsAreNotResolvedBeforeFormatting:
    def test_no_text_format_argument_is_resolved_first(self):
        found = _findings()
        hint = "pass the Text (or the exception) itself; Text.format fills each half"
        assert found == [], hint
