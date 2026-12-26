"""What one idea came to: :class:`IdeaMark`.

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Optional

from omnia.core.reviewer.ease_pipeline import EASE_NAMES, MeasuredEase


@dataclass(frozen=True)
class IdeaMark:
    """One idea's answer, judged once: it is never answered again in the same showing.

    Attributes:
        index: The idea's 0-based place in the lesson.
        right: Whether the answer was right.
        heard: What was said or typed, or the option picked (``""``: nothing).
        option: The 0-based option picked, or None.
        graded: What grades it, as a card's one answer would be; None: nothing does.
        spoken: It was answered aloud.
    """

    index: int
    right: bool
    heard: str = ""
    option: Optional[int] = None
    graded: Optional[MeasuredEase] = None
    spoken: bool = False

    @property
    def grade(self) -> str:
        """The grade's name, as Anki's button says it; ``""`` when nothing graded it."""
        return EASE_NAMES.get(int(self.graded), "") if self.graded is not None else ""

    def payload(self) -> dict[str, Any]:
        """The mark as the page reads it (keys are append-only: a template contract)."""
        graded = self.graded
        return {
            "index": self.index,
            "right": self.right,
            "heard": self.heard,
            "option": self.option,
            "ease": int(graded) if graded is not None else None,
            "grade": self.grade,
            "percent": round(graded.score * 100) if graded is not None else None,
            "spoken": self.spoken,
        }
