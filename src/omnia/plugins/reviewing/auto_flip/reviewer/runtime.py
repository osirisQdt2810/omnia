"""What Auto Flip offers other plugins while it runs (:class:`AutoFlipRuntime`, ADR-019)."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

#: Published while this plugin is enabled: an object with ``grades(card) -> bool``, for a
#: plugin that must know whether the card on screen will be graded by timer (false in
#: Semi-auto flip, where the learner moves on from the answer), ``flips_question(card) ->
#: bool``, for one that must know whether a timer will turn THIS question over (false in
#: Semi-auto move on, where the learner flips it), ``hold_question(card_id)``,
#: for a plugin that draws a question on the card which the learner must answer before it may
#: be turned over (memory_stage's answer overlay), and ``hold_answer(card_id)`` /
#: ``release_answer(card_id)``, for a plugin that opens something on the answer side the
#: learner is reading (voice_answer's Pronunciation check): the answer is not graded by timer
#: until it is released, and ``leave_grade(card_id)``, for a card the learner grades by its own
#: design: its question and its steps are timed, its grade never is. Calls are only ever added
#: to it.
RUNTIME_SERVICE = "auto_flip.runtime"


class AutoFlipRuntime:
    """What :data:`RUNTIME_SERVICE` hands out: a few calls, not the plugin."""

    def __init__(
        self,
        grades: Callable[[Any], bool],
        hold: Callable[[int], None],
        flips_question: Callable[[Any], bool],
        hold_answer: Callable[[int], None],
        release_answer: Callable[[int], None],
        leave_grade: Callable[[int], None],
    ) -> None:
        self._grades = grades
        self._hold = hold
        self._flips_question = flips_question
        self._hold_answer = hold_answer
        self._release_answer = release_answer
        self._leave_grade = leave_grade

    def grades(self, card: Any) -> bool:
        """Auto Flip is switched on (Ctrl+J) and will grade ``card``'s answer by timer."""
        return self._grades(card)

    def flips_question(self, card: Any) -> bool:
        """A timer will turn ``card``'s question over: on, its deck flips, and the question is
        not the learner's to flip (Semi-auto move on)."""
        return self._flips_question(card)

    def hold_question(self, card_id: int) -> None:
        """Never turn ``card_id``'s question over by timer: something on it awaits an answer.

        The hold lasts until that card is answered; its answer side is timed as usual.
        """
        self._hold(card_id)

    def hold_answer(self, card_id: int) -> None:
        """Do not grade ``card_id``'s answer by timer: the learner is reading something on it.

        The countdown stops (or is never armed) until :meth:`release_answer`, or until the card
        is answered another way.
        """
        self._hold_answer(card_id)

    def release_answer(self, card_id: int) -> None:
        """Time ``card_id``'s answer again, its full delay from now (nothing if not held)."""
        self._release_answer(card_id)

    def leave_grade(self, card_id: int) -> None:
        """The learner grades ``card_id``: no timer presses a button on its back, until the card
        is answered. What it asks (its question, its steps) is timed as ever."""
        self._leave_grade(card_id)
