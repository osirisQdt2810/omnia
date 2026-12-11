"""Anki's scheduler for one simulated card: where each of the four answers takes it, and when.

Pure: no ``aqt``/``anki`` imports. The journey preview (:mod:`.simulation`) answers one card with
the grade the learner picks; this works out what Anki's FSRS scheduler would do with it, on the
card's preset (:class:`~.fsrs.Scheduling`), without fuzz and without a real clock:

* **Memory** (:class:`~.fsrs.FsrsModel`): a new card's first answer sets it; an answer the same
  day as the one before is a short-term step; an answer days later is a recall (Hard, Good,
  Easy) or a lapse (Again), at the recall left by then.
* **A new or learning card** walks its learning steps: Again goes back to the first step, Hard
  repeats the step (the first one waits between it and the next, or half as long again when it
  is the only one), Good moves to the next step or graduates, Easy graduates at once.
* **No steps**: with no (re)learning steps, an Again, Hard or Good whose FSRS interval is under
  half a day keeps the card (re)learning for that long, as Anki's FSRS short-term scheduling does
  (:attr:`~.fsrs.Scheduling.short_term`); otherwise it graduates at its interval.
* **A review card**: Again is a lapse, into the relearning steps (walked like learning steps),
  or, with none, straight to its next interval; Hard, Good and Easy each wait their own interval,
  Good's at least a day more than Hard's and Easy's a day more than Good's, as Anki keeps them.
* A graduating or review answer waits whole days, from the start of the day it was given on; a
  step waits its minutes. Every answer is given when the card is due.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Optional

from omnia.gui.reviewing.word_mastery.journey.fsrs import (
    FsrsModel,
    Grade,
    MemoryState,
    Scheduling,
)
from omnia.plugins.reviewing.word_mastery.stages.memory import CardState

#: Minutes in a day.
DAY = 1440.0


@dataclass(frozen=True)
class SimulatedCard:
    """A simulated card when it is next due: its state, memory and when it was answered.

    Attributes:
        state: Anki's card state (new, learning, review, relearning).
        memory: Its FSRS memory; None until it is first answered.
        step: Which of its (re)learning steps it is on, from 0.
        due: When it is due, in minutes since its first review.
        answered: When it was last answered, in the same minutes.
        wait: How long its last answer made it wait, in minutes (whole days for an interval).
    """

    state: CardState = CardState.NEW
    memory: Optional[MemoryState] = None
    step: int = 0
    due: float = 0.0
    answered: float = 0.0
    wait: float = 0.0

    @property
    def day(self) -> int:
        """The day it is due on, from 0 (the day of its first review)."""
        return int(self.due // DAY)

    @property
    def elapsed_days(self) -> int:
        """Whole days between its last answer and when it is due, as FSRS counts them."""
        return self.day - int(self.answered // DAY)


class CardScheduler:
    """Answers a :class:`SimulatedCard` as Anki's FSRS scheduler would (see the module docstring)."""

    def __init__(self, scheduling: Scheduling) -> None:
        self._s = scheduling
        self._fsrs = FsrsModel(scheduling)

    def outcomes(self, card: SimulatedCard) -> dict[Grade, SimulatedCard]:
        """The card after each of the four answers, given when it is due."""
        memories = {grade: self._memory(card, grade) for grade in Grade}
        if card.state is CardState.REVIEW:
            return self._reviewed(card, memories)
        steps = self._steps(card)
        good_graduates = self._next_step(card.step, Grade.GOOD, len(steps)) is None
        days = self._graduating_days(memories, after_good=good_graduates)
        outcomes: dict[Grade, SimulatedCard] = {}
        for grade, memory in memories.items():
            at = self._next_step(card.step, grade, len(steps))
            short = None if steps or grade is Grade.EASY else self._short_wait(memory)
            if short is not None:
                outcomes[grade] = self._in_minutes(card, memory, 0, short)
            elif at is None:
                outcomes[grade] = self._in_days(card, memory, days[grade])
            else:
                minutes = self._step_minutes(steps, card.step, at, grade)
                outcomes[grade] = self._in_minutes(card, memory, at, minutes)
        return outcomes

    def _reviewed(
        self, card: SimulatedCard, memories: dict[Grade, MemoryState]
    ) -> dict[Grade, SimulatedCard]:
        """A review card's answers: a lapse, or an interval each, kept in order."""
        top = self._s.maximum_interval
        hard = self._fsrs.interval(memories[Grade.HARD].stability)
        good = min(
            top, max(self._fsrs.interval(memories[Grade.GOOD].stability), hard + 1)
        )
        easy = min(
            top, max(self._fsrs.interval(memories[Grade.EASY].stability), good + 1)
        )
        lapsed = memories[Grade.AGAIN]
        relearning = self._s.relearning_steps
        short = relearning[0] if relearning else self._short_wait(lapsed)
        if short is not None:
            again = replace(
                self._in_minutes(card, lapsed, 0, short), state=CardState.RELEARNING
            )
        else:
            again = self._in_days(card, lapsed, self._fsrs.interval(lapsed.stability))
        return {
            Grade.AGAIN: again,
            Grade.HARD: self._in_days(card, memories[Grade.HARD], hard),
            Grade.GOOD: self._in_days(card, memories[Grade.GOOD], good),
            Grade.EASY: self._in_days(card, memories[Grade.EASY], easy),
        }

    def _memory(self, card: SimulatedCard, grade: Grade) -> MemoryState:
        if card.memory is None:
            return self._fsrs.first(grade)
        if card.elapsed_days == 0:
            return self._fsrs.same_day(card.memory, grade)
        recall = self._fsrs.retrievability(card.memory.stability, card.elapsed_days)
        return self._fsrs.review(card.memory, recall, grade)

    def _short_wait(self, memory: MemoryState) -> Optional[float]:
        """The minutes FSRS keeps a card with no steps waiting, when under half a day."""
        days = self._fsrs.days(memory.stability)
        return days * DAY if self._s.short_term and days < 0.5 else None

    def _graduating_days(
        self, memories: dict[Grade, MemoryState], *, after_good: bool
    ) -> dict[Grade, int]:
        """Each answer's interval if it graduates; Easy's a day past Good's when both do."""
        days = {g: self._fsrs.interval(m.stability) for g, m in memories.items()}
        if after_good:
            top = self._s.maximum_interval
            days[Grade.EASY] = min(top, max(days[Grade.EASY], days[Grade.GOOD] + 1))
        return days

    def _steps(self, card: SimulatedCard) -> tuple[float, ...]:
        if card.state is CardState.RELEARNING:
            return self._s.relearning_steps
        return self._s.learning_steps

    @staticmethod
    def _next_step(step: int, grade: Grade, count: int) -> Optional[int]:
        """The step an answer moves a (re)learning card to; None when it graduates."""
        if grade is Grade.EASY or count == 0:
            return None
        if grade is Grade.AGAIN:
            return 0
        if grade is Grade.HARD:
            return step
        return step + 1 if step + 1 < count else None

    @staticmethod
    def _step_minutes(
        steps: tuple[float, ...], step: int, at: int, grade: Grade
    ) -> float:
        """How long a step waits; Hard on the first one waits between it and the next."""
        if grade is Grade.HARD and step == 0:
            if len(steps) > 1:
                return (steps[0] + steps[1]) / 2
            return min(steps[0] * 1.5, steps[0] + DAY)
        return steps[at]

    @staticmethod
    def _in_minutes(
        card: SimulatedCard, memory: MemoryState, step: int, minutes: float
    ) -> SimulatedCard:
        state = card.state if card.state is not CardState.NEW else CardState.LEARNING
        return SimulatedCard(
            state=state,
            memory=memory,
            step=step,
            due=card.due + minutes,
            answered=card.due,
            wait=minutes,
        )

    @staticmethod
    def _in_days(card: SimulatedCard, memory: MemoryState, days: int) -> SimulatedCard:
        return SimulatedCard(
            state=CardState.REVIEW,
            memory=memory,
            due=(card.day + days) * DAY,
            answered=card.due,
            wait=days * DAY,
        )
