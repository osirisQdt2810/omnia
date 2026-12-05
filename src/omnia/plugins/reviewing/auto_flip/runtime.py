"""What Auto Flip offers other plugins while it runs (:class:`AutoFlipRuntime`, ADR-019)."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

#: Published while this plugin is enabled: an object with ``grades(card) -> bool``, for a
#: plugin that must know whether the card on screen will be graded by timer (word_mastery
#: tells card templates, so a template does not wait for a click that will never come),
#: ``flips_question(card) -> bool``, for one that must know whether a timer will turn THIS
#: question over (false in Semi-auto mode, where the learner flips it: word_mastery's answer
#: overlay asks the learner to mark a spoken answer only then), and ``hold_question(card_id)``,
#: for a plugin that draws a question on the card which the learner must answer before it may
#: be turned over (word_mastery's answer overlay). Calls are only ever added to it.
RUNTIME_SERVICE = "auto_flip.runtime"


class AutoFlipRuntime:
    """What :data:`RUNTIME_SERVICE` hands out: three calls, not the plugin."""

    def __init__(
        self,
        grades: Callable[[Any], bool],
        hold: Callable[[int], None],
        flips_question: Callable[[Any], bool],
    ) -> None:
        self._grades = grades
        self._hold = hold
        self._flips_question = flips_question

    def grades(self, card: Any) -> bool:
        """Auto Flip is switched on (Ctrl+J) and will grade ``card``'s deck by timer."""
        return self._grades(card)

    def flips_question(self, card: Any) -> bool:
        """A timer will turn ``card``'s question over: on, its deck flips, and not Semi-auto."""
        return self._flips_question(card)

    def hold_question(self, card_id: int) -> None:
        """Never turn ``card_id``'s question over by timer: something on it awaits an answer.

        The hold lasts until that card is answered; its answer side is timed as usual.
        """
        self._hold(card_id)
