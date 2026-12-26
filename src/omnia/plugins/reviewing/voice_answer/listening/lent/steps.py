"""Voice Answer on a card asked in steps: :class:`StepListening`.

A feature may cut its card's question into steps, each with a question and an answer of its own
(:class:`~omnia.core.reviewer.side.CardSteps`). Nothing of Voice Answer is made anew for one: as a
step is asked, the question's take listens as on a card just shown; as its answer shows, the
verdict is said and the back's listener does what the card's After answering settings say. Only
what the two turn is the step (the reviewer bridge, and the take's own delivery), and only the
moments they start at differ: they are the steps' changes, not Anki's hooks.

No ``aqt`` import.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any, Optional

from omnia.core.components.config.note_types import CardSwitch, NoteTypeSettings
from omnia.core.reviewer.side import ANSWER, QUESTION, CardSteps
from omnia.core.system import anki_compat
from omnia.plugins.reviewing.voice_answer.feedback.verdict import VerdictAnnouncer


class StepListening:
    """Runs the card's own listeners step by step.

    Args:
        owner: Voice Answer's id.
        question: A question is asked (the plugin's ``reviewer_did_show_question``).
        answer: An answer shows (its ``reviewer_did_show_answer``).
        stop: Drops the takes in progress, the question's and the back's.
        verdict: Says verdicts, while any card says them.
        draw: Draws the question side's own scripts on the card on screen.
        play: Plays the verdict's clips through Anki's player.
    """

    def __init__(
        self,
        owner: str,
        *,
        question: Callable[[Any], None],
        answer: Callable[[Any], None],
        stop: Callable[[], None],
        verdict: Callable[[], Optional[VerdictAnnouncer]],
        draw: Callable[[Any], None],
        play: Callable[[list[Any]], None] = anki_compat.play_audio_tags,
    ) -> None:
        self._owner = owner
        self._question = question
        self._answer = answer
        self._stop = stop
        self._verdict = verdict
        self._draw = draw
        self._play = play

    def start(self, settings: NoteTypeSettings[Any], config: Any) -> None:
        """Follow the steps from now on (told before a timer, which waits for the verdict), and
        offer the switch of ``settings``' cards, stored in ``config``."""
        CardSteps.follow(self._owner, self.changed, speaks=True)
        CardSwitch(self._owner, settings, config, on_set=self._switched).publish()

    def stop(self) -> None:
        """Follow them no more, and take the switch back."""
        CardSteps.unfollow(self._owner)
        CardSwitch.withdraw(self._owner)

    def changed(self, card: Any) -> None:
        """The step on ``card`` changed: whatever ran for the one before stops, then its own
        side starts as a card's does."""
        steps = CardSteps.of(card)
        side = steps.side if steps is not None and not steps.timed_only else None
        self._stop()
        verdict = self._verdict()
        if verdict is not None:
            verdict.reset()
        if side == QUESTION:
            self._question(card)
        elif side == ANSWER:
            if verdict is not None:
                verdict.announce(card, self._play)
            self._answer(card)

    def _switched(self, card: Any, on: bool) -> None:
        """The card's own switch was pressed: its question is listened to from now, or no more."""
        self._stop()
        if not on:
            return
        self._draw(card)
        steps = CardSteps.of(card)
        if steps is not None and steps.timed_only:
            return
        side = steps.side if steps is not None else anki_compat.reviewer_side()
        if side == QUESTION:
            self._question(card)

    @staticmethod
    def may_record(card: Any) -> bool:
        """The record key was pressed on ``card``: whether there is something to answer. A step
        whose audio still plays is asked now, as a press during a card's audio listens at once.
        """
        steps = CardSteps.of(card)
        if steps is None:
            return True
        if steps.timed_only:
            return False
        if steps.side is None:
            steps.ask_now()
        return steps.side is not None
