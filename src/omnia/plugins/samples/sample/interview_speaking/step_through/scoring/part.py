"""One part's score, and how the card marks it: :class:`PartScore`.

A part is answered one of a few ways (:data:`KINDS`): said aloud, typed, an option picked,
skipped (nothing given where something was asked), or answered to oneself (``self``: no
microphone, nothing to measure, so it is not scored and does not count). Its score is 0..1, and
its mark what the back shows before it: ✓ from :data:`OK_FROM`, ◐ from :data:`HALF_FROM`, ✗
below.

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Optional

SAID = "said"
TYPED = "typed"
CHOICE = "choice"
SKIPPED = "skipped"
SELF = "self"
KINDS = (SAID, TYPED, CHOICE, SKIPPED, SELF)
#: A part scored this high is marked ✓, this high ◐, lower ✗.
OK_FROM = 0.8
HALF_FROM = 0.5
#: The marks, by name, as the card draws them.
MARKS = {"ok": "✓", "half": "◐", "miss": "✗"}


@dataclass(frozen=True)
class PartScore:
    """How one part was answered, and what it scored.

    Attributes:
        index: The part, from 0.
        kind: One of :data:`KINDS`.
        score: 0..1; None for a part answered to oneself (not scored, not counted).
        heard: What was said, typed or picked (``""``: nothing).
        phrases: ``(phrase, said)`` for each of the part's key phrases, when checked.
        detail: How the score was made, in words (a spoken score's breakdown), or ``""``.
    """

    index: int
    kind: str
    score: Optional[float] = None
    heard: str = ""
    phrases: tuple[tuple[str, bool], ...] = ()
    detail: str = ""

    def __post_init__(self) -> None:
        if self.score is not None:
            object.__setattr__(self, "score", max(0.0, min(1.0, float(self.score))))

    @classmethod
    def skipped(cls, index: int) -> PartScore:
        """Nothing given where an answer was asked: 0."""
        return cls(index, SKIPPED, 0.0)

    @property
    def scored(self) -> bool:
        """It counts toward the card's score."""
        return self.score is not None

    @property
    def mark(self) -> str:
        """``"ok"``, ``"half"`` or ``"miss"``; ``""`` for a part not scored."""
        if self.score is None:
            return ""
        if round(self.score, 4) >= OK_FROM:
            return "ok"
        return "half" if round(self.score, 4) >= HALF_FROM else "miss"

    @property
    def percent(self) -> str:
        """``"80%"`` (whole percents: a part is read at a glance); ``"–"`` when not scored."""
        return "–" if self.score is None else f"{round(self.score * 100)}%"

    def payload(self) -> dict[str, Any]:
        """What the card draws for it (JSON-ready)."""
        return {
            "k": self.index,
            "kind": self.kind,
            "score": self.score,
            "percent": self.percent,
            "mark": self.mark,
            "symbol": MARKS.get(self.mark, ""),
            "heard": self.heard,
            "phrases": [{"phrase": p, "said": said} for p, said in self.phrases],
        }
