"""A lesson card's grade: :class:`LessonMark`, its lowest idea's.

Each idea is graded as a card's one answer is; the card gets the lowest of those grades, so an
idea that failed brings the whole lesson back. An idea nothing graded is left out. A card turned
over early counts its unanswered ideas as Again, but only when at least one idea was graded: with
nothing graded at all, the learner's own press stands. So it does while an answer still waits for
its ticks and every other one is Good: that answer may yet be the lowest.

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

from typing import Optional

from omnia.core.reviewer.ease_pipeline import EASE_MIN, EASE_NAMES, MeasuredEase
from omnia.plugins.samples.sample.shared_features.lesson_walk.marking.mark import (
    IdeaMark,
)
from omnia.plugins.samples.sample.shared_features.lesson_walk.marking.showing import (
    LessonWalk,
)

#: Good: an answer with no ticks yet may still come out below it.
_GOOD = 3


class LessonMark:
    """What a walk grades its card at.

    Args:
        walk: The showing's ideas and marks.
    """

    def __init__(self, walk: LessonWalk) -> None:
        self._walk = walk

    @property
    def over(self) -> bool:
        """Whether nothing more is answered: every idea is, or the card was turned over."""
        return self._walk.finished or self._walk.closed

    @property
    def waits(self) -> bool:
        """Whether the card has no grade because an answer has no ticks yet."""
        unticked = any(mark.unticked for mark in self._walk.marks)
        return self.over and unticked and self.lowest() is None

    def lowest(self) -> Optional[tuple[str, MeasuredEase]]:
        """The deciding idea's label and its grade; None: nothing grades the card (yet)."""
        graded = [
            (mark.graded, mark.index)
            for mark in self._walk.marks
            if mark.graded is not None
        ]
        if not self.over or not graded:
            return None
        ease, index = min(graded, key=lambda each: (int(each[0]), each[0].score))
        missing = self._missing()
        if missing is not None and int(ease) > EASE_MIN:
            # Not reached is not recalled: the grade is read off what the others were.
            ease, index = MeasuredEase(EASE_MIN, 0.0, ease.source), missing
        elif int(ease) >= _GOOD and any(mark.unticked for mark in self._walk.marks):
            return None
        return self._walk.ideas[index].label, ease

    def _missing(self) -> Optional[int]:
        """The first idea left unanswered by a card turned over early."""
        for index in range(len(self._walk.ideas)):
            if self._walk.mark_of(index) is None:
                return index
        return None

    def line(self) -> str:
        """``"Name Good · Day Again → Again"``: each idea, then the card's grade. In English on
        the card and in Grading Status alike: labels, and Anki's grade names."""
        lowest = self.lowest()
        parts = []
        for index, idea in enumerate(self._walk.ideas):
            mark = self._walk.mark_of(index)
            if mark is not None:
                parts.append(f"{idea.label} {self._said(mark)}")
            elif lowest is not None:
                parts.append(f"{idea.label} {EASE_NAMES[EASE_MIN]}")
        line = " · ".join(parts)
        if lowest is None:
            return line
        return f"{line} → {EASE_NAMES.get(int(lowest[1]), '')}"

    @staticmethod
    def _said(mark: IdeaMark) -> str:
        if mark.checked and not mark.grade:
            return "not graded"
        return mark.grade or ("✓" if mark.right else "✗")
