"""An option clicked on a choice: :class:`ChoicePick`.

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ChoicePick:
    """An option clicked on a choice card: right or wrong, and how long it took.

    Memory Stages grades nothing (ADR-094): a pick is published as a core answer event, and
    whoever grades answers (Answer Grading's Choice section) grades it.

    Attributes:
        card_id: The card the choice was drawn on.
        correct: The option picked is the answer.
        elapsed_ms: From the choice drawn to the click, in milliseconds (0: not measured).
    """

    card_id: int
    correct: bool
    elapsed_ms: int = 0
