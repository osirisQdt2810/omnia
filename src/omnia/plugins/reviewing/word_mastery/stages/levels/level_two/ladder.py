"""How one Level-2 target climbs and falls, answer by answer (:class:`Ladder`).

Pure: no ``aqt``/``anki`` imports. Each target of a card has its own place on the ladder
(:class:`Rung`): Level 2's choice, cue or typing, or back at Level 1 after a miss at Level 2's
choice. A new target starts at the choice. Its streak counts right answers in a row (positive)
or misses in a row (negative):

* ``move_up_after`` right answers in a row move it up one rung (Level 1 → choice → cue → type);
* ``move_down_after`` misses in a row move it down one (type → cue → choice);
* a miss at the choice sends it back to Level 1 when the template says so, else it stays;
* the streak starts again at every move, and stays as it is while the card is not at Level 2
  (after a lapse or a break, the target goes on from where it was).

A right answer is Good or Easy; Again and Hard are misses.
"""

from __future__ import annotations

import enum
from dataclasses import dataclass

from omnia.plugins.reviewing.word_mastery.stages.forms.form import AnswerForm

_EASE_GOOD = 3


class Rung(enum.IntEnum):
    """Where a target stands (its stored digit)."""

    LEVEL_ONE = 0
    CHOICE = 1
    CUE = 2
    TYPE = 3

    @property
    def form(self) -> AnswerForm:
        """The form Level 2 asks at this rung (Level 1's own form at :attr:`LEVEL_ONE`)."""
        return {
            Rung.CHOICE: AnswerForm.CHOICE,
            Rung.CUE: AnswerForm.CUE,
            Rung.TYPE: AnswerForm.TYPE,
        }.get(self, AnswerForm.CHOICE)


@dataclass(frozen=True)
class TargetState:
    """One target's place: its rung and its streak (``+n`` right, ``-n`` missed in a row)."""

    rung: Rung = Rung.CHOICE
    streak: int = 0


def is_right(ease: int) -> bool:
    """An answer graded ``ease`` counts as right on the ladder (Good or Easy)."""
    return ease >= _EASE_GOOD


@dataclass(frozen=True)
class Ladder:
    """One card template's ladder rules (see the module docstring)."""

    up_after: int = 1
    down_after: int = 1
    choice_miss_to_level_one: bool = True

    def after(self, state: TargetState, right: bool) -> TargetState:
        """``state`` after one answer, right or missed."""
        if right:
            streak = max(state.streak, 0) + 1
            if streak >= self.up_after and state.rung < Rung.TYPE:
                return TargetState(Rung(state.rung + 1), 0)
            return TargetState(state.rung, streak)
        streak = min(state.streak, 0) - 1
        if state.rung == Rung.CHOICE:
            if self.choice_miss_to_level_one:
                return TargetState(Rung.LEVEL_ONE, 0)
            return TargetState(state.rung, streak)
        if state.rung > Rung.CHOICE and -streak >= self.down_after:
            return TargetState(Rung(state.rung - 1), 0)
        return TargetState(state.rung, streak)
