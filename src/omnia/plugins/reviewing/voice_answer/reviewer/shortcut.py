"""Whether the record shortcut is free among the reviewer's own keys (pure).

The shortcut is added to the reviewer's key list (``state_shortcuts_will_change``), where Qt
does not resolve a duplicate: two bindings of one sequence make it ambiguous and NEITHER fires,
so a clash with one of Anki's keys would silently kill both. It is therefore checked here and,
on a clash, not bound — and the learner is told which key to change.

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

from collections.abc import Iterable
from typing import Any

_MODIFIERS = ("ctrl", "meta", "alt", "shift")


def normalise_shortcut(sequence: str) -> str:
    """A comparable form of a key sequence: ``"Shift+ctrl+r"`` -> ``"ctrl+shift+r"``.

    Case-insensitive and modifier-order-insensitive, which is how Qt reads them. A sequence it
    cannot read (a ``Qt.Key`` enum in Anki's list) is returned as its ``str``, so it compares
    unequal rather than raising.
    """
    parts = [part.strip().lower() for part in str(sequence).split("+")]
    if len(parts) > 1 and parts[-1] == "":
        # "Ctrl++" is Ctrl and the plus key.
        parts = [*parts[:-2], "+"]
    modifiers = sorted((p for p in parts[:-1] if p in _MODIFIERS), key=_MODIFIERS.index)
    return "+".join([*modifiers, parts[-1]]) if parts else ""


class ReviewerShortcut:
    """The configured record key, and whether a reviewer key list already uses it."""

    def __init__(self, sequence: str) -> None:
        self.sequence = (sequence or "").strip()

    def clashes_with(self, bindings: Iterable[Any]) -> bool:
        """Whether any ``(key, callback)`` pair in ``bindings`` holds the same sequence."""
        if not self.sequence:
            return False
        wanted = normalise_shortcut(self.sequence)
        for binding in bindings:
            key = binding[0] if isinstance(binding, (tuple, list)) else binding
            if isinstance(key, str) and normalise_shortcut(key) == wanted:
                return True
        return False
