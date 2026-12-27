"""A lesson card's grade, from its ideas' grades: :class:`LessonMark`.

Each idea is graded as a card's one answer is, and the learner chose what the card makes of them
(``grade_by``, the note type's setting):

* :data:`LOWEST`: the lowest of those grades, so an idea that failed brings the whole lesson back;
* :data:`AVERAGE`: their average, Again to Easy counted 1 to 4;
* :data:`SHARE`: the share of ideas that were right, by the card's own bands
  (:meth:`~omnia.core.reviewer.ease_pipeline.AnswerMarks.share`);
* :data:`WORDS`: the share of all their words that were right, by the same bands: short lines written
  from hearing them, where one word is much of a line and little of the card.

An idea nothing graded is left out. A card turned over early counts its unanswered ideas as Again,
but only when at least one idea was graded: with nothing graded at all, the learner's own press
stands. So it does while an answer still waits for its ticks and may yet change the grade.

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any, NamedTuple, Optional

from omnia.core.language.i18n import Text
from omnia.core.reviewer.ease_pipeline import EASE_MIN, EASE_NAMES, MeasuredEase
from omnia.plugins.samples.sample.shared_features.lesson_walk.marking.mark import (
    IdeaMark,
)
from omnia.plugins.samples.sample.shared_features.lesson_walk.marking.showing import (
    LessonWalk,
)

AVERAGE = "average"
SHARE = "share"
WORDS = "words"

#: The grade a share of right ideas earns on the card; None: nothing grades it.
Bands = Callable[[float], Optional[MeasuredEase]]


class CardGrade(NamedTuple):
    """The card's grade, and what it was read off.

    Attributes:
        named: What decided it: the lowest idea's label, or what was counted (a ``Text``).
        ease: The grade.
    """

    named: Any
    ease: MeasuredEase


class LessonMark:
    """What a walk grades its card at.

    Args:
        walk: The showing's ideas and marks, and how the learner has them graded.
        bands: Grades a share of right ideas on this card.
    """

    def __init__(self, walk: LessonWalk, bands: Bands = lambda _share: None) -> None:
        self._walk = walk
        self._bands = bands

    @property
    def over(self) -> bool:
        """Whether nothing more is answered: every idea is, or the card was turned over."""
        return self._walk.finished or self._walk.closed

    @property
    def waits(self) -> bool:
        """Whether the card has no grade because an answer has no ticks yet."""
        return self.over and self._unticked and self.grade() is None

    @property
    def _unticked(self) -> bool:
        return any(mark.unticked for mark in self._walk.marks)

    def grade(self) -> Optional[CardGrade]:
        """The card's grade; None: nothing grades the card (yet)."""
        graded = [mark for mark in self._walk.marks if mark.graded is not None]
        if not self.over or not graded:
            return None
        if self._walk.grade_by == AVERAGE:
            return self._average(graded)
        if self._walk.grade_by == SHARE:
            return self._share(graded)
        if self._walk.grade_by == WORDS:
            return self._words()
        return self._lowest(graded)

    def _lowest(self, graded: list[IdeaMark]) -> Optional[CardGrade]:
        ease, index = self._least(graded)
        missing = self._missing()
        if missing is not None and int(ease) > EASE_MIN:
            # Not reached is not recalled: the grade is read off what the others were.
            ease, index = MeasuredEase(EASE_MIN, 0.0, ease.source), missing
        elif int(ease) > EASE_MIN and self._unticked:
            return None  # that answer may yet be the lowest
        return CardGrade(f"“{self._walk.ideas[index].label}”", ease)

    def _average(self, graded: list[IdeaMark]) -> Optional[CardGrade]:
        """Half way between two grades is the lower one."""
        if self._unticked:
            return None
        eases = [mark.graded for mark in graded if mark.graded is not None]
        count = len(eases) + self._left_out
        total = sum(int(ease) for ease in eases) + EASE_MIN * self._left_out
        lower, over = divmod(total, count)
        return CardGrade(
            Text("the average of the ideas", "trung bình của các ý"),
            MeasuredEase(
                lower + (2 * over > count),
                sum(ease.score for ease in eases) / count,
                self._least(graded)[0].source,
            ),
        )

    def _share(self, graded: list[IdeaMark]) -> Optional[CardGrade]:
        if self._unticked:
            return None
        count = len(graded) + self._left_out
        right = sum(mark.right for mark in graded)
        ease = self._bands(right / count)
        if ease is None:
            return None
        named = Text("{right} of {count} ideas right", "đúng {right} trên {count} ý")
        return CardGrade(named.format(right=right, count=count), ease)

    def _words(self) -> Optional[CardGrade]:
        """Every idea's words together; an idea left out, or not judged word by word, counts too."""
        if self._unticked:
            return None
        got = of = 0
        for index, idea in enumerate(self._walk.ideas):
            mark = self._walk.mark_of(index)
            if mark is not None and mark.words is not None:
                got, of = got + mark.words[0], of + mark.words[1]
                continue
            of += idea.words
            got += idea.words if mark is not None and mark.right else 0
        ease = self._bands(got / of)
        if ease is None:
            return None
        named = Text("{right} of {count} words right", "đúng {right} trên {count} từ")
        return CardGrade(named.format(right=got, count=of), ease)

    @staticmethod
    def _least(graded: list[IdeaMark]) -> tuple[MeasuredEase, int]:
        """The lowest grade given, and whose it is."""
        grades = [(m.graded, m.index) for m in graded if m.graded is not None]
        return min(grades, key=lambda each: (int(each[0]), each[0].score))

    @property
    def _left_out(self) -> int:
        """How many ideas a card turned over early left unanswered."""
        return len(self._walk.ideas) - len(self._walk.marks)

    def _missing(self) -> Optional[int]:
        """The first idea left unanswered by a card turned over early."""
        for index in range(len(self._walk.ideas)):
            if self._walk.mark_of(index) is None:
                return index
        return None

    def told(self) -> dict[str, str]:
        """The card's grade as its page shows it: how it is worked out, and Anki's name for it
        (``""``: none yet). A template contract: keys are append-only."""
        return {"by": self._walk.grade_by, "grade": self._name()}

    def _name(self) -> str:
        found = self.grade()
        return "" if found is None else EASE_NAMES.get(int(found.ease), "")

    def line(self) -> str:
        """``"Name Good · Day Again → Again"``: each idea, then the card's grade. In English on
        the card and in Grading Status alike: labels, and Anki's grade names."""
        grade = self._name()
        parts = []
        for index, idea in enumerate(self._walk.ideas):
            mark = self._walk.mark_of(index)
            if mark is not None:
                parts.append(f"{idea.label} {self._said(mark)}")
            elif grade:
                parts.append(f"{idea.label} {EASE_NAMES[EASE_MIN]}")
        line = " · ".join(parts)
        return f"{line} → {grade}" if grade else line

    @staticmethod
    def _said(mark: IdeaMark) -> str:
        if mark.checked and not mark.grade:
            return "not graded"
        return mark.grade or ("✓" if mark.right else "✗")
