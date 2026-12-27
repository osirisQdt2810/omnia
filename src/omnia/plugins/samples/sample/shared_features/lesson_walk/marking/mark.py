"""What one idea came to: :class:`IdeaMark`.

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import asdict, dataclass
from typing import Any, Optional

from omnia.core.reviewer.ease_pipeline import EASE_NAMES, MeasuredEase

#: The longest line of a teacher's note.
MAX_NOTE = 600


@dataclass(frozen=True)
class TeacherNote:
    """What a teacher says of one free answer, one line each (``""``: nothing).

    Attributes:
        good: What was good.
        fix: The one thing to fix.
        better: The learner's own answer, said better.
        error: Why there is no note, when it was asked for.
        more: The other things to fix.
    """

    good: str = ""
    fix: str = ""
    better: str = ""
    error: str = ""
    more: tuple[str, ...] = ()

    @classmethod
    def of(cls, said: Mapping[str, Any]) -> TeacherNote:
        """The note in ``said``, whoever wrote it; what is no text is left out."""
        more = said.get("more")
        return cls(
            good=_line(said.get("good")),
            fix=_line(said.get("fix")),
            better=_line(said.get("better")),
            error=_line(said.get("error")),
            more=tuple(map(_line, more)) if isinstance(more, (list, tuple)) else (),
        )


def _line(words: Any) -> str:
    return " ".join(str(words or "").split())[:MAX_NOTE]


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
        checked: It is judged by what it does (the idea's checks), not by a key.
        ticks: Each check, met or not (``()``: nobody has said yet).
        own: The ticks are the learner's.
        pending: A teacher's note is on its way; it brings the ticks and the grade.
        note: What the teacher said.
        short: Its card counted something against it (far too short for what was asked, copied
            from the task): Hard at most, whatever is ticked.
        unmet: The checks its card counted as not done: no teacher's note ticks them.
        words: How many of its words were right, of how many asked; None: it was not judged
            word by word.
    """

    index: int
    right: bool
    heard: str = ""
    option: Optional[int] = None
    graded: Optional[MeasuredEase] = None
    spoken: bool = False
    checked: bool = False
    ticks: tuple[bool, ...] = ()
    own: bool = False
    pending: bool = False
    note: Optional[TeacherNote] = None
    short: bool = False
    unmet: tuple[int, ...] = ()
    words: Optional[tuple[int, int]] = None

    @property
    def unticked(self) -> bool:
        """Whether its checks still wait for somebody to tick them (a note, or the learner)."""
        return self.checked and not self.ticks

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
            **(self._checks() if self.checked else {}),
        }

    def _checks(self) -> dict[str, Any]:
        return {
            "free": True,
            "ticks": list(self.ticks),
            "own": self.own,
            "pending": self.pending,
            "note": asdict(self.note) if self.note is not None else None,
            "short": self.short,
        }
