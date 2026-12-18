"""The grades Answer Grading measured for the cards on screen: :class:`StagedGrades`.

Both sections measure before the card is answered: a typed answer when the answer side reports
its markup, a choice or a quiz when its event arrives. What they measured waits here until the
real answer takes it (or a preview peeks at it), and is forgotten when the next question shows.

A choice wins over the box: Memory Stages hides the typing box at a choice and types the pick
into it, so a box filled by a click is never graded as typing (:meth:`StagedGrades.chose`).

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Optional

from omnia.core.reviewer.answer_events import AnswerEvent
from omnia.core.reviewer.ease_pipeline import AdjustedScore, GradeSource, MeasuredEase


@dataclass(frozen=True)
class _Typed:
    ease: Optional[int]  # None: the band is switched off, the press stands
    ratio: float
    adjusted: Optional[AdjustedScore] = None


@dataclass(frozen=True)
class _Choice:
    ease: int
    score: float
    event: AnswerEvent
    raw: Optional[float] = None
    deductions: tuple[tuple[Any, float], ...] = ()
    adjusted: Optional[AdjustedScore] = None


@dataclass
class StagedGrades:
    """Per card: the typed grade and the choice grade measured, until the answer takes one."""

    _typed: dict[int, _Typed] = field(default_factory=dict)
    _choice: dict[int, _Choice] = field(default_factory=dict)

    def stage_typed(
        self,
        card_id: int,
        ease: Optional[int],
        ratio: float,
        adjusted: Optional[AdjustedScore] = None,
    ) -> None:
        """A typed answer graded at ``ratio`` (after ``adjusted``, the showing's
        adjustments); ``ease`` None: its band is off."""
        self._typed[card_id] = _Typed(ease, ratio, adjusted)

    def stage_choice(
        self,
        card_id: int,
        ease: int,
        score: float,
        event: AnswerEvent,
        raw: Optional[float] = None,
        deductions: tuple[tuple[Any, float], ...] = (),
        adjusted: Optional[AdjustedScore] = None,
    ) -> None:
        """A choice or quiz graded ``ease`` at ``score`` (``raw`` before its own
        ``deductions``, then ``adjusted``); the typed grade stays out."""
        self._choice[card_id] = _Choice(ease, score, event, raw, deductions, adjusted)
        self._typed.pop(card_id, None)

    def chose(self, card_id: int) -> bool:
        """A choice or quiz graded this card: its typing box is not graded."""
        return card_id in self._choice

    def event(self, card_id: int) -> Optional[AnswerEvent]:
        """The choice or quiz that graded this card, if one did."""
        choice = self._choice.get(card_id)
        return choice.event if choice is not None else None

    def ratio(self, card_id: int) -> Optional[float]:
        """The typed accuracy measured for this card, if any (band on or off)."""
        typed = self._typed.get(card_id)
        return typed.ratio if typed is not None else None

    def take(self, card_id: int, *, apply: bool) -> Optional[MeasuredEase]:
        """The grade for this card: the choice's, else the typed one; None: nothing.

        The real answer (``apply``) consumes both, so the card is graded once; a preview peeks.
        """
        choice = self._choice.get(card_id)
        typed = self._typed.get(card_id)
        if apply:
            self.forget(card_id)
        if choice is not None:
            return MeasuredEase(
                choice.ease,
                choice.score,
                GradeSource.CHOICE,
                choice.raw,
                choice.deductions,
                adjusted=choice.adjusted,
            )
        if typed is None or typed.ease is None:
            return None
        return MeasuredEase(
            typed.ease, typed.ratio, GradeSource.TYPED, adjusted=typed.adjusted
        )

    def forget(self, card_id: Optional[int] = None) -> None:
        """Forget ``card_id``'s grades, or every card's."""
        if card_id is None:
            self._typed.clear()
            self._choice.clear()
            return
        self._typed.pop(card_id, None)
        self._choice.pop(card_id, None)

    def __bool__(self) -> bool:
        return bool(self._typed or self._choice)
