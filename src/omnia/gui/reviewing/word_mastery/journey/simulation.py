"""One note's learning journey, simulated: how its card is asked at each review if every answer is Good.

Pure: no ``aqt``/``anki`` imports. The journey preview shows a real card of the learner's as it
would be asked review after review. Nothing about the card is read but its id and its note's
fields: its memory is simulated with FSRS (:class:`~.fsrs.FsrsModel`) from a new card on, and
each review is planned by the plugin's own planner
(:class:`~omnia.plugins.reviewing.word_mastery.stages.forms.ShowPlanner`): its form from the
note type's :class:`~omnia.plugins.reviewing.word_mastery.stages.forms.FormPolicy`, its swaps
by the seeded pick (seed = card id + reviews so far), its hint by the
:class:`~omnia.plugins.reviewing.word_mastery.quiz.HintMaker`.

* **Review 1** is the card as new; the rest of the deck's learning steps follow the same day;
  each later review comes one FSRS interval after the one before, at the recall left by then.
* **Forward only.** All answers Good, the form only ever rises (choice → cue → type → type with
  a swap). An interval rounded short can leave recall a hair under a threshold; such a review
  is shown at the form already reached, and says so (:attr:`Reason.FORWARD`).
* **It ends** at a stable Type: the first review at the type level that swaps (or the first one
  at all when this note can never swap), or after :data:`MAX_STEPS` reviews.

A self-asking template (no answer field) has no form: its steps show the type level by the same
test, and the back audio its swaps play at it.
"""

from __future__ import annotations

import enum
from collections.abc import Mapping
from dataclasses import dataclass, field, replace
from typing import Optional

from omnia.core.language.notes.field_kind import FieldKind
from omnia.gui.reviewing.word_mastery.journey.fsrs import (
    FsrsModel,
    MemoryState,
    Scheduling,
)
from omnia.plugins.reviewing.word_mastery.quiz import HintMaker
from omnia.plugins.reviewing.word_mastery.stages.forms import (
    AnswerForm,
    FormPolicy,
    ShowPlan,
    ShowPlanner,
)
from omnia.plugins.reviewing.word_mastery.stages.memory import (
    CardMemory,
    CardState,
    Recall,
)
from omnia.plugins.reviewing.word_mastery.stages.template_spec import TemplateSpec

#: The most reviews one note's journey shows before the next note's starts.
MAX_STEPS = 12

#: How far along the path each form is.
_RANK = {AnswerForm.CHOICE: 0, AnswerForm.CUE: 1, AnswerForm.TYPE: 2}


class Reason(enum.Enum):
    """Why a review is asked at its level."""

    NEW = "new"
    LEARNING = "learning"
    LOW_RECALL = "low_recall"
    SHORT_MEMORY = "short_memory"
    LOW_FOR_TYPE = "low_for_type"
    TYPE = "type"
    FORWARD = "forward"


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
        last: The journey ends with this review.
    """

    review: int
    day: int
    stability: float
    recall: float
    level: AnswerForm
    reason: Reason
    plan: ShowPlan
    last: bool = False

    @property
    def swapped(self) -> bool:
        """A side of the card swaps at this review."""
        return self.plan.front_swap is not None or self.plan.back_swap is not None


class LearningJourney:
    """Simulates one note's card of one template, review by review (see the module docstring).

    Args:
        policy: The note type's thresholds.
        spec: The card template's setup.
        scheduling: The card's options preset, for FSRS.
        hints: Picks a cue's style (the plugin's own by default).
    """

    def __init__(
        self,
        policy: FormPolicy,
        spec: TemplateSpec,
        scheduling: Scheduling,
        hints: Optional[HintMaker] = None,
    ) -> None:
        self._policy = policy
        self._spec = spec
        self._scheduling = scheduling
        self._fsrs = FsrsModel(scheduling)
        self._planner = ShowPlanner(policy, hints or HintMaker())

    def steps(self, card_id: int, fields: Mapping[str, str]) -> list[JourneyStep]:
        """The card's reviews, from new to a stable Type (``fields``: its note's, as stored)."""
        path = _Path(card_id, fields, can_swap=self._can_swap(fields))
        self._add(path, CardMemory(CardState.NEW, Recall(0.0, 0.0, self._decay)), 0)
        state = self._fsrs.first()
        for _ in range(max(0, self._scheduling.learning_steps - 1)):
            if path.done:
                return path.steps
            learning = CardMemory(CardState.LEARNING, self._recall(state, 0))
            self._add(path, learning, 0, state)
            state = self._fsrs.same_day(state)
        day = 0
        while not path.done:
            interval = self._fsrs.interval(state.stability)
            day += interval
            memory = CardMemory(CardState.REVIEW, self._recall(state, interval))
            self._add(path, memory, day, state)
            state = self._fsrs.review(state, memory.recall.retrievability)
        return path.steps

    def _add(
        self,
        path: _Path,
        memory: CardMemory,
        day: int,
        state: Optional[MemoryState] = None,
    ) -> None:
        """The next review of ``path``, at ``memory``; held at the level already reached."""
        reps = len(path.steps)
        level = self._policy.form_for(memory)
        reason = self._reason(memory, level)
        plan = self._plan(path, reps, memory)
        if _RANK[level] < _RANK[path.floor]:
            shown = self._at_level(path.floor, memory.recall.stability_days)
            level, reason = self._policy.form_for(shown), Reason.FORWARD
            plan = self._plan(path, reps, shown)
        path.floor = level
        step = JourneyStep(
            review=reps + 1,
            day=day,
            stability=state.stability if state is not None else 0.0,
            recall=memory.recall.retrievability if state is not None else 0.0,
            level=level,
            reason=reason,
            plan=plan,
        )
        at_type = level is AnswerForm.TYPE
        path.done = (at_type and (step.swapped or not path.can_swap)) or (
            reps + 1 >= MAX_STEPS
        )
        path.steps.append(replace(step, last=True) if path.done else step)

    @property
    def _decay(self) -> float:
        return self._scheduling.decay

    def _recall(self, state: MemoryState, elapsed: float) -> Recall:
        return Recall(state.stability, elapsed, self._decay)

    def _plan(self, path: _Path, reps: int, memory: CardMemory) -> ShowPlan:
        return self._planner.plan(
            card_id=path.card_id,
            reps=reps,
            spec=self._spec,
            memory=memory,
            fields=path.fields,
        )

    def _reason(self, memory: CardMemory, level: AnswerForm) -> Reason:
        """Why ``memory`` asks at ``level``, as :meth:`FormPolicy.form_for` decides it."""
        if memory.is_new:
            return Reason.NEW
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
        """A memory the policy asks at ``level``: the path never goes back, nor jumps ahead.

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

    def _can_swap(self, fields: Mapping[str, str]) -> bool:
        """This note can swap at the type level: a share, and a pair whose target it fills."""
        spec = self._spec
        pairs = (*spec.front_swaps, *spec.back_audio_swaps)
        filled = any(FieldKind.of(fields.get(p.target, "") or "") for p in pairs)
        return spec.swap_share > 0 and filled


@dataclass
class _Path:
    """One journey as its steps are added: the note, the level reached, and whether it ended."""

    card_id: int
    fields: Mapping[str, str]
    can_swap: bool
    floor: AnswerForm = AnswerForm.CHOICE
    steps: list[JourneyStep] = field(default_factory=list)
    done: bool = False
