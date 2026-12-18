"""What a showing's round does at review beyond its panel (:class:`ReviewRound`).

Reaches Anki only through :mod:`omnia.core.system.anki_compat`. For the card on screen, from its
plan's :class:`~..stages.levels.Round`:

* **accepted answers** — a Level-2 round declares the answers its typing box accepts on the core
  seam (:class:`~omnia.core.reviewer.answer_events.AcceptedAnswers`): any of the target's items when it is typed, the pinned item at
  a choice or a cue. Answer Grading then grades the typed answer against the closest of them,
  and Voice Answer listens for them;
* **the item's sound** — the back plays the item's clip from the target's Sound field; with none,
  a spoken copy when the target says so (:class:`~..extraction.sound.speech.ItemSpeech`): made
  while the question is on screen, played when the answer shows if the card was drawn before it
  was ready;
* **the ladder** — the round's target moves on its ladder by the answer's final grade, written
  into the card's custom data with the answer itself (so Undo takes it back too);
* **a miss at Level 2** — graded as the template says (Hard by default), a rule of the ease
  pipeline over whatever the graders measured (Memory Stages grades nothing itself, ADR-094).
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any, Optional

from omnia.core.components.logs import get_logger
from omnia.core.language.i18n import t
from omnia.core.reviewer.answer_events import AnswerEvents
from omnia.core.reviewer.ease_pipeline import EASE_NAMES, GraderStatus
from omnia.core.system import anki_compat
from omnia.plugins.reviewing.word_mastery.extraction.sound.speech import ItemSpeech
from omnia.plugins.reviewing.word_mastery.overlay.builder import OverlayQuestion
from omnia.plugins.reviewing.word_mastery.stages.levels import Round
from omnia.plugins.reviewing.word_mastery.stages.levels.level_two import (
    LADDER_KEY,
    LadderRecord,
    MissGrade,
    TargetState,
    is_right,
)
from omnia.plugins.reviewing.word_mastery.stages.plan import ShowPlan

logger = get_logger("word_mastery")


class ReviewRound:
    """One enable's review-time effects of the showing on screen (see the module docstring).

    Args:
        plugin_id: The plugin's id (its grading status names it).
        name: The plugin's display name.
        plan_for: The plan of a card's showing (the plugin's, shared by every part of it).
        drawn_on: The panel's question drawn on a card, if any.
        answers: The core answer seam (its ``accepted`` answers).
        speech: Speaks an item with no clip of its own.
    """

    def __init__(
        self,
        plugin_id: str,
        name: str,
        plan_for: Callable[[Any], Optional[ShowPlan]],
        drawn_on: Callable[[Any], Optional[OverlayQuestion]],
        answers: AnswerEvents,
        speech: ItemSpeech,
    ) -> None:
        self._id = plugin_id
        self._name = name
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
        round_ = self._round(card, level=2)
        if round_ is None:
            return
        drawn = self._drawn_on(card)
        asked = drawn.kind if drawn is not None else None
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
                "word_mastery: no room in the card's custom data for its ladder"
            )
        return ease_tuple

    def miss_rule(self, card: Any, ease: int, *, apply: bool = True) -> Optional[int]:
        """The ease pipeline's rule: a Level-2 miss becomes the template's miss grade."""
        miss = self._miss_grade(card)
        return miss.apply(int(ease)) if miss is not None else None

    def describe(self, card: Any) -> Optional[GraderStatus]:
        """What the rule does to the card on screen, for Grading Status."""
        miss = self._miss_grade(card)
        round_ = self._round(card, level=2)
        if miss is None or round_ is None:
            return None
        grade = EASE_NAMES[miss.ease]
        return GraderStatus(
            self._id,
            self._name,
            t("Level 2", "Level 2"),
            t("a miss → {grade}", "trả lời sai → {grade}", grade=grade),
            t(
                "Level 2 asks “{label}”: a miss is graded {grade}.",
                "Level 2 hỏi “{label}”: trả lời sai được chấm {grade}.",
                label=round_.badge,
                grade=grade,
            ),
        )

    def _miss_grade(self, card: Any) -> Optional[MissGrade]:
        """The miss grade of the Level-2 round on ``card``; None for any other showing."""
        plan = self._plan_for(card) if card is not None else None
        round_ = plan.round if plan is not None else None
        if plan is None or round_ is None or round_.level != 2:
            return None
        return MissGrade(plan.spec.level_two.miss_grade)

    def _round(self, card: Any, *, level: int) -> Optional[Round]:
        if card is None:
            return None
        plan = self._plan_for(card)
        round_ = plan.round if plan is not None else None
        return round_ if round_ is not None and round_.level == level else None
