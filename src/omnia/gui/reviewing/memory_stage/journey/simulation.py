"""One note's learning journey, simulated: how its card is asked at each review, as it is answered.

Pure: no ``aqt``/``anki`` imports. The journey preview shows a real card of the learner's as it
would be asked review after review, each answered with the grade the learner picks. Nothing
about the card is read but its id and its note's fields: its memory and its due dates are
simulated from a new card on (:class:`~.scheduler.CardScheduler`, FSRS on the card's preset),
and each review is planned by the plugin's own planner
(:class:`~omnia.plugins.reviewing.memory_stage.stages.plan.ShowPlanner`): its form from the
note type's :class:`~omnia.plugins.reviewing.memory_stage.stages.forms.FormPolicy`, its swaps
by the seeded pick (seed = card id + reviews so far), its hint by the
:class:`~omnia.plugins.reviewing.memory_stage.quiz.HintMaker`.

* **Review 1** is the card as new. Each answer gives the next review, when the scheduler says it
  is due, at the memory and the recall it has by then: a path of states, each built on the one
  before, so the same answers always give the same path.
* **A lapse lowers the form.** Again sends a review card to its relearning steps (a choice,
  as the plugin asks any card in them), or with none to an interval at its lowered memory;
  either way the form is worked out from that memory again, as the reviewer works it out.
* **Otherwise the form holds.** An interval rounded short can leave recall a hair under a
  threshold after a passing answer; such a review is shown at the form already reached, and
  says so (:attr:`Reason.HELD`). Only Again lets the form fall.
* **Secure** is the plugin's own test (:meth:`FormPolicy.is_secure`): the card's next card in
  the unlock chain would unlock. A lapse never locks that card again; the plugin keeps a
  released card open.

A self-asking template (no answer field) has no form: its steps show the type level by the same
test, and the back audio its swaps play at it.
"""

from __future__ import annotations

import enum
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Optional

from omnia.gui.reviewing.memory_stage.journey.fsrs import Grade, Scheduling
from omnia.gui.reviewing.memory_stage.journey.scheduler import (
    CardScheduler,
    SimulatedCard,
)
from omnia.plugins.reviewing.memory_stage.quiz import HintMaker
from omnia.plugins.reviewing.memory_stage.stages.forms import AnswerForm, FormPolicy
from omnia.plugins.reviewing.memory_stage.stages.memory import (
    CardMemory,
    CardState,
    Recall,
)
from omnia.plugins.reviewing.memory_stage.stages.plan import ShowPlan, ShowPlanner
from omnia.plugins.reviewing.memory_stage.stages.template_spec import TemplateSpec

#: How far along the path each form is.
RANK = {AnswerForm.CHOICE: 0, AnswerForm.CUE: 1, AnswerForm.TYPE: 2}


class Reason(enum.Enum):
    """Why a review is asked at its level."""

    NEW = "new"
    LEARNING = "learning"
    RELEARNING = "relearning"
    LOW_RECALL = "low_recall"
    SHORT_MEMORY = "short_memory"
    LOW_FOR_TYPE = "low_for_type"
    TYPE = "type"
    HELD = "held"


@dataclass(frozen=True)
class JourneyStep:
    """One simulated review of the note's card.

    Attributes:
        review: Its number, from 1 (the card as new).
        day: Days since the first review.
        stability: ``S`` in days at this review (0 for a new card).
        recall: ``R`` at this review (0 for a new card).
        level: The level the memory asks at (choice, cue, type); a self-asking card's too.
        reason: Why it is at that level.
        plan: The showing, as the reviewer would plan it.
        card: The simulated card, due now; what each answer does to it is worked from it.
        secure: The card is secure now: the next card of its chain would unlock.
        answered: The answer the review before was given; None at the first review.
        before: The level the review before was asked at; None at the first review.
    """

    review: int
    day: int
    stability: float
    recall: float
    level: AnswerForm
    reason: Reason
    plan: ShowPlan
    card: SimulatedCard
    secure: bool = False
    answered: Optional[Grade] = None
    before: Optional[AnswerForm] = None

    @property
    def swapped(self) -> bool:
        """A side of the card swaps at this review."""
        return self.plan.front_swap is not None or self.plan.back_swap is not None


class LearningJourney:
    """Simulates one note's card of one template, answer by answer (see the module docstring).

    Args:
        policy: The note type's thresholds.
        spec: The card template's setup.
        scheduling: The card's options preset, for FSRS and its steps.
        card_id: The card (it seeds each review's swaps and hint).
        fields: Its note's fields, as stored, by name.
        hints: Picks a cue's style (the plugin's own by default).
    """

    def __init__(
        self,
        policy: FormPolicy,
        spec: TemplateSpec,
        scheduling: Scheduling,
        *,
        card_id: int,
        fields: Mapping[str, str],
        hints: Optional[HintMaker] = None,
    ) -> None:
        self._policy = policy
        self._spec = spec
        self._decay = scheduling.decay
        self._scheduler = CardScheduler(scheduling)
        self._planner = ShowPlanner(policy, hints or HintMaker())
        self._card_id = card_id
        self._fields = fields

    def first(self) -> JourneyStep:
        """The card's first review: a new card."""
        return self._step(SimulatedCard(), review=1, floor=AnswerForm.CHOICE)

    def answer(self, step: JourneyStep, grade: Grade) -> JourneyStep:
        """The review after ``step``, answered with ``grade``."""
        card = self._scheduler.outcomes(step.card)[grade]
        floor = AnswerForm.CHOICE if grade is Grade.AGAIN else step.level
        return self._step(
            card,
            review=step.review + 1,
            floor=floor,
            answered=grade,
            before=step.level,
        )

    def waits(self, step: JourneyStep) -> dict[Grade, float]:
        """How long each answer to ``step`` makes the card wait, in minutes."""
        outcomes = self._scheduler.outcomes(step.card)
        return {grade: card.wait for grade, card in outcomes.items()}

    def _step(
        self,
        card: SimulatedCard,
        *,
        review: int,
        floor: AnswerForm,
        answered: Optional[Grade] = None,
        before: Optional[AnswerForm] = None,
    ) -> JourneyStep:
        """The review of ``card`` now due; held at ``floor`` when its memory asks lower."""
        memory = self._memory(card)
        reps = review - 1
        level = self._policy.form_for(memory)
        reason = self._reason(memory, level)
        plan = self._plan(reps, memory)
        if RANK[level] < RANK[floor]:
            shown = self._at_level(floor, memory.recall.stability_days)
            level, reason = self._policy.form_for(shown), Reason.HELD
            plan = self._plan(reps, shown)
        studied = card.memory is not None
        return JourneyStep(
            review=review,
            day=card.day,
            stability=memory.recall.stability_days if studied else 0.0,
            recall=memory.recall.retrievability if studied else 0.0,
            level=level,
            reason=reason,
            plan=plan,
            card=card,
            secure=self._policy.is_secure(memory),
            answered=answered,
            before=before,
        )

    def _memory(self, card: SimulatedCard) -> CardMemory:
        """The card's memory as the plugin reads it when the card is due."""
        if card.memory is None:
            return CardMemory(CardState.NEW, Recall(0.0, 0.0, self._decay))
        recall = Recall(card.memory.stability, card.elapsed_days, self._decay)
        return CardMemory(card.state, recall)

    def _plan(self, reps: int, memory: CardMemory) -> ShowPlan:
        return self._planner.plan(
            card_id=self._card_id,
            reps=reps,
            spec=self._spec,
            memory=memory,
            fields=self._fields,
        )

    def _reason(self, memory: CardMemory, level: AnswerForm) -> Reason:
        """Why ``memory`` asks at ``level``, as :meth:`FormPolicy.form_for` decides it."""
        if memory.is_new:
            return Reason.NEW
        if memory.state is CardState.RELEARNING:
            return Reason.RELEARNING
        if memory.unsettled:
            return Reason.LEARNING
        if level is AnswerForm.CHOICE:
            return Reason.LOW_RECALL
        if level is AnswerForm.TYPE:
            return Reason.TYPE
        if memory.recall.stability_days < self._policy.type_stability_days:
            return Reason.SHORT_MEMORY
        return Reason.LOW_FOR_TYPE

    def _at_level(self, level: AnswerForm, stability: float) -> CardMemory:
        """A memory the policy asks at ``level``: a passing answer never lowers the form.

        A cue is held by a memory shorter than Type needs; when Type needs none to speak of,
        by a recall between the choice's and Type's.
        """
        policy = self._policy
        if level is AnswerForm.TYPE:
            days = max(stability, policy.type_stability_days, 1.0)
            return CardMemory(CardState.REVIEW, Recall(days, 0.0, self._decay))
        days = max(min(stability, policy.type_stability_days / 2), 0.01)
        short = CardMemory(CardState.REVIEW, Recall(days, 0.0, self._decay))
        if policy.form_for(short) is level:
            return short
        target = (policy.choice_below + policy.type_retrievability) / 2
        return CardMemory(CardState.REVIEW, self._recall_at(target))

    def _recall_at(self, retrievability: float) -> Recall:
        """A one-day memory, read when its recall has fallen to ``retrievability``."""
        decay = self._decay
        factor = 0.9 ** (-1.0 / decay) - 1.0
        elapsed = (max(retrievability, 1e-6) ** (-1.0 / decay) - 1.0) / factor
        return Recall(1.0, max(elapsed, 0.0), decay)
