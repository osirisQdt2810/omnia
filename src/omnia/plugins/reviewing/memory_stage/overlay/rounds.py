"""What a showing's round does at review beyond its panel (:class:`ReviewRound`).

Reaches Anki only through :mod:`omnia.core.system.anki_compat`. For the card on screen, from its
plan's :class:`~..asking.levels.Round`:

* **accepted answers** — a Level-2 round declares the answers its typing box accepts on the core
  seam (:class:`~omnia.core.reviewer.answer_events.AcceptedAnswers`): any of the target's items when it is typed, the pinned item at
  a choice or a cue. Answer Grading then grades the typed answer against the closest of them,
  and Voice Answer listens for them. A Level-1 answer of items asked as a choice declares
  itself as its option shows it (``a · b``, :meth:`~..asking.levels.Round.declares`): the pick
  typed into the box is compared with that, not with the field's own ``a || b``;
* **the item's sound** — the back plays the item's clip from the target's Sound field; with none,
  a spoken copy when the target says so (:class:`~..sound.speech.ItemSpeech`): made
  while the question is on screen, played when the answer shows if the card was drawn before it
  was ready;
* **the ladder** — the round's target moves on its ladder by the answer's final grade, written
  into the card's custom data with the answer itself (so Undo takes it back too).

What a Level-2 answer is graded is the graders' business: the plugin declares the round's reward
on the ease pipeline (ADR-112), and Memory Stages grades nothing itself (ADR-094).
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any, Optional

from omnia.core.components.logs import get_logger
from omnia.core.reviewer.answer_events import AnswerEvents
from omnia.core.system import anki_compat
from omnia.plugins.reviewing.memory_stage.asking.levels import Round
from omnia.plugins.reviewing.memory_stage.asking.levels.level_two import (
    LADDER_KEY,
    LadderRecord,
    TargetState,
    is_right,
)
from omnia.plugins.reviewing.memory_stage.asking.plan import ShowPlan
from omnia.plugins.reviewing.memory_stage.overlay.builder import OverlayQuestion
from omnia.plugins.reviewing.memory_stage.sound.speech import ItemSpeech

logger = get_logger("memory_stage")


class ReviewRound:
    """One enable's review-time effects of the showing on screen (see the module docstring).

    Args:
        plan_for: The plan of a card's showing (the plugin's, shared by every part of it).
        drawn_on: The panel's question drawn on a card, if any.
        answers: The core answer seam (its ``accepted`` answers).
        speech: Speaks an item with no clip of its own.
    """

    def __init__(
        self,
        plan_for: Callable[[Any], Optional[ShowPlan]],
        drawn_on: Callable[[Any], Optional[OverlayQuestion]],
        answers: AnswerEvents,
        speech: ItemSpeech,
    ) -> None:
        self._plan_for = plan_for
        self._drawn_on = drawn_on
        self._answers = answers
        self._speech = speech
        # Card id of a Level-2 round whose spoken item was not ready when its card was drawn.
        self._unspoken: Optional[int] = None

    # --- the question ----------------------------------------------------------------------
    def on_question(self, card: Any) -> None:
        """Declare what the box accepts, and get a spoken item ready."""
        self._unspoken = None
        round_ = self._round(card)
        if round_ is None:
            return
        drawn = self._drawn_on(card)
        asked = drawn.kind if drawn is not None else None
        if not round_.declares(asked):
            return
        self._answers.accepted.declare(int(card.id), round_.accepted(asked))
        item = round_.item
        if item is not None and not item.clip and round_.speak:
            if not self._speech.cached(item.answer):
                self._unspoken = int(card.id)
            self._speech.prepare(item.answer)

    def on_answer_shown(self, card: Any) -> None:
        """Play a spoken item that was not ready when the card was drawn, once it is."""
        if card is None or self._unspoken != int(card.id):
            return
        self._unspoken = None
        round_ = self._round(card, level=2)
        if round_ is None or round_.item is None:
            return
        name = self._speech.cached(round_.item.answer)
        if name:
            self._speech.play(name)

    def clip_for(self, round_: Round) -> str:
        """The media file a Level-2 round's back plays (``""``: none, yet)."""
        item = round_.item
        if item is None:
            return ""
        if item.clip:
            return item.clip
        return self._speech.cached(item.answer) if round_.speak else ""

    # --- the answer ------------------------------------------------------------------------
    def stage_ladder(
        self, ease_tuple: tuple[bool, int], reviewer: Any, card: Any
    ) -> tuple[bool, int]:
        """``reviewer_will_answer_card``: move the round's target by the final grade.

        Returns ``ease_tuple`` unchanged (a filter that only watches). The new place is written
        into the scheduling state the answer saves, so it lands with the review.
        """
        proceed, ease = ease_tuple
        if not proceed or card is None:
            return ease_tuple
        plan = self._plan_for(card)
        round_ = plan.round if plan is not None else None
        if plan is None or round_ is None or not round_.target:
            return ease_tuple
        stored = anki_compat.card_custom_data(card)
        state = LadderRecord.read(stored).get(round_.target, TargetState())
        moved = plan.spec.level_two.ladder().after(state, is_right(int(ease)))
        value = LadderRecord.with_state(stored, round_.target, moved)
        if not anki_compat.stage_answer_custom_data(
            reviewer, int(ease), LADDER_KEY, value
        ):
            logger.warning(
                "memory_stage: no room in the card's custom data for its ladder"
            )
        return ease_tuple

    def _round(self, card: Any, *, level: Optional[int] = None) -> Optional[Round]:
        """``card``'s round (None: none, or not at ``level`` when one is named)."""
        if card is None:
            return None
        plan = self._plan_for(card)
        round_ = plan.round if plan is not None else None
        if round_ is None or level not in (None, round_.level):
            return None
        return round_
