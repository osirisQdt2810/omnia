"""Qt calls that do not exist on every PyQt6 Anki ships with.

``QTimer.singleShot(msec, context, slot)`` — the overload that ties the call to a receiver — is
missing from PyQt6 6.9.1: the call raises ``TypeError``. In the note-maintenance preview it sat
in a ``sectionResized`` handler, so the error fired as the dialog laid itself out and every
preview opened on Anki's error dialog. The stubbed suite cannot see it (its ``QTimer`` takes
anything), so the shape itself is refused: a timer that must die with its owner is a
``QTimer(owner)`` with ``setSingleShot(True)``.
"""

from __future__ import annotations

import ast
from pathlib import Path

from tests.conftest import SRC_ROOT

_SRC = SRC_ROOT / "omnia"


def _context_single_shots(path: Path) -> list[int]:
    """The lines of ``path`` that call ``singleShot`` with more than two arguments."""
    tree = ast.parse(path.read_text(encoding="utf-8"))
    return [
        node.lineno
        for node in ast.walk(tree)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and node.func.attr == "singleShot"
        and len(node.args) > 2
    ]


class TestQtCalls:
    def test_no_single_shot_takes_a_context_object(self):
        found = {
            str(path.relative_to(_SRC)): lines
            for path in sorted(_SRC.rglob("*.py"))
            if (lines := _context_single_shots(path))
        }

        assert found == {}, (
            "QTimer.singleShot(msec, context, slot) raises TypeError on PyQt6 6.9.1; "
            f"use a QTimer owned by the widget instead: {found}"
        )
