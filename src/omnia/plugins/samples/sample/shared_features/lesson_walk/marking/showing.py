"""One showing of a lesson card: :class:`LessonWalk`, its ideas and what each came to.

Every showing starts at the first idea with none answered; an idea is answered once. A card with
several exercises on the same material (a film's scene) hands over the ideas of the one on screen;
what the others came to is kept, so one gone back to is still answered.

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Optional

from omnia.plugins.samples.sample.shared_features.lesson_walk.marking.idea import Idea
from omnia.plugins.samples.sample.shared_features.lesson_walk.marking.mark import (
    IdeaMark,
)

#: How a card is graded until the learner says otherwise: at its lowest idea.
LOWEST = "lowest"


class LessonWalk:
    """The ideas of one showing (``card_id``, ``reps``) and their marks.

    Args:
        card_id: The card shown.
        reps: Its review count then: a card shown again is another showing.
    """

    def __init__(self, card_id: int, reps: int) -> None:
        self.card_id = card_id
        self.reps = reps
        self._ideas: tuple[Idea, ...] = ()
        self._marks: dict[int, IdeaMark] = {}
        self._exercise = ""
        # The ideas and marks of the exercises not on screen, by the exercise's name.
        self._kept: dict[str, tuple[tuple[Idea, ...], dict[int, IdeaMark]]] = {}
        self._closed = False
        #: The learner grades the card: its ideas are judged one by one, and grade nothing.
        self.self_graded = False
        #: What the card's grade is made of (:mod:`.grade`).
        self.grade_by = LOWEST

    @property
    def showing(self) -> tuple[int, int]:
        """The showing this walk belongs to."""
        return self.card_id, self.reps

    @property
    def exercise(self) -> str:
        """The exercise on screen, on a card with several (``""``: the card has one)."""
        return self._exercise

    @property
    def ideas(self) -> tuple[Idea, ...]:
        """The ideas, in lesson order (none until the page reported them)."""
        return self._ideas

    @property
    def marks(self) -> tuple[IdeaMark, ...]:
        """The marks so far, in lesson order."""
        return tuple(self._marks[index] for index in sorted(self._marks))

    @property
    def under_way(self) -> bool:
        """Whether the page told its ideas, in any exercise, and the card was not turned over."""
        return bool(self._ideas or self._kept) and not self._closed

    @property
    def closed(self) -> bool:
        """Whether the card was turned over: nothing more is answered."""
        return self._closed

    @property
    def finished(self) -> bool:
        """Whether every idea was answered."""
        return bool(self._ideas) and len(self._marks) == len(self._ideas)

    def begin(self, ideas: Sequence[Idea], exercise: str = "") -> bool:
        """Take the page's ideas; whether the walk is on. The same ideas again (the page was
        redrawn in this showing, or ``exercise`` is gone back to) keep their marks; others (the
        note was edited) start over.

        ``exercise`` names them on a card with several: two may ask the very same ideas (a line
        written down, a line said), and an answer to one is none to the other.
        """
        if self._closed or not ideas:
            return False
        if exercise != self._exercise or not self._ideas:
            self.pause()
            self._exercise = exercise
            self._ideas, self._marks = self._kept.pop(exercise, ((), {}))
        if tuple(ideas) != self._ideas:
            self._ideas, self._marks = tuple(ideas), {}
        return True

    def pause(self) -> None:
        """Nothing is asked for now (the page shows something to read or hear): no idea waits,
        and the marks are kept until their exercise comes back."""
        if self._ideas:
            self._kept[self._exercise] = (self._ideas, self._marks)
        self._ideas, self._marks = (), {}

    def mark_of(self, index: int) -> Optional[IdeaMark]:
        """What idea ``index`` came to; None while it waits."""
        return self._marks.get(index)

    def waits(self, index: int) -> bool:
        """Whether idea ``index`` is still to be answered."""
        inside = 0 <= index < len(self._ideas)
        return inside and not self._closed and index not in self._marks

    def next_waiting(self) -> Optional[int]:
        """The first idea still to be answered; None: none is."""
        return next((i for i in range(len(self._ideas)) if self.waits(i)), None)

    def record(self, mark: IdeaMark) -> bool:
        """Keep ``mark``; False when its idea is answered already, or is none of these."""
        if not self.waits(mark.index):
            return False
        self._marks[mark.index] = mark
        return True

    def amend(self, mark: IdeaMark) -> bool:
        """Put ``mark`` in the place of its idea's first one: a teacher's note came, or the
        learner corrected its ticks, which may be after the card was turned over. False when
        that idea was not answered."""
        if mark.index not in self._marks:
            return False
        self._marks[mark.index] = mark
        return True

    def told(self, on_screen: Optional[int]) -> str:
        """The walk in words, a line per idea, for whoever helps the learner with it.

        Args:
            on_screen: The idea on screen; None: the whole lesson is.
        """
        lines = [f"This lesson has {len(self._ideas)} parts, asked one after another."]
        for index, idea in enumerate(self._ideas):
            here = " (on the screen now)" if index == on_screen else ""
            lines.append(
                f"{index + 1}. {idea.label}{here}: {self._came_to(index, idea)}"
            )
            if here and idea.question:
                # With its code, its steps and what its picture shows.
                lines.append(f"   It asks: {idea.question}")
        return "\n".join(lines)

    def _came_to(self, index: int, idea: Idea) -> str:
        mark = self._marks.get(index)
        if mark is None:
            return "not answered"
        how = "said" if mark.spoken else "answered"
        given = (
            f'the learner {how} "{idea.in_words(mark.heard)}"'
            if mark.heard
            else "no answer"
        )
        if mark.checked:
            return self._checked(idea, mark, given if mark.heard else "")
        if mark.right:
            return f"{given}, right"
        return (
            f'{given}, wrong; the answer is "{idea.in_words(idea.answer)}"'
            if idea.answer
            else f"{given}, wrong"
        )

    @staticmethod
    def _checked(idea: Idea, mark: IdeaMark, given: str) -> str:
        """A free answer: what it does of what a good one does, and the teacher's note."""
        parts = [given or ("answered aloud, not heard" if mark.own else "no answer")]
        if mark.ticks:
            who = "the learner's own ticks" if mark.own else "the teacher's ticks"
            ticks = "; ".join(
                f"{check}: {'yes' if met else 'no'}"
                for check, met in zip(idea.checks, mark.ticks, strict=False)
            )
            parts.append(f"{who}: {ticks}")
        if mark.note is not None:
            fixes = "; ".join(filter(None, (mark.note.fix, *mark.note.more)))
            said = (("to fix", fixes), ("better", mark.note.better))
            parts.extend(f"{what}: {words}" for what, words in said if words)
        return "; ".join(parts)

    def close(self) -> None:
        """The card is turned over: an idea not answered stays so."""
        self._closed = True
