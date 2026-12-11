"""FSRS for a card's answers: its stability, difficulty, recall and next interval.

Pure: no ``aqt``/``anki`` imports. The journey preview (:mod:`.simulation`) walks one card
review by review, each answered with the grade the learner picks, and needs what FSRS says at
each one. These are FSRS-6's formulas (Anki 25.07+, fsrs-rs); a preset that holds FSRS-5 or
FSRS-4.5 parameters is read as FSRS-6 with the parts those versions lack switched off, as fsrs-rs
fills them. The forgetting curve is the one Memory Stages reads a card's memory with
(:class:`~omnia.plugins.reviewing.word_mastery.stages.memory.Recall`). ``G`` is the grade
(Again 1, Hard 2, Good 3, Easy 4):

* first answer: ``S = w[G-1]``, ``D = w4 - e^(w5*(G-1)) + 1`` (a FSRS-4.5 set's ``w4..w6`` are
  converted to this form first, as fsrs-rs converts them);
* a same-day answer (a learning step): ``S *= e^(w17*(G-3+w18)) * S^-w19``, never lower for
  Good or Easy (fsrs-rs, unlike py-fsrs, lets Hard lower it);
* an answer a day or more later, with recall ``R``: Hard, Good, Easy:
  ``S *= 1 + e^w8 * (11 - D) * S^-w9 * (e^(w10*(1 - R)) - 1)``, times ``w15`` for Hard and
  ``w16`` for Easy; Again (a lapse):
  ``S = min(w11 * D^-w12 * ((S+1)^w13 - 1) * e^(w14*(1 - R)), S / e^(w17*w18))``;
* every answer moves ``D`` by ``-w6*(G-3)``, damped by ``(10 - D)/9``, then pulls it toward
  ``D0(Easy)`` by ``w7``;
* the next interval is when recall falls to the desired retention:
  ``I = S / factor * (retention^(-1/decay) - 1)`` days (:meth:`FsrsModel.days`); a review waits
  it rounded, within ``1..maximum interval`` (:meth:`FsrsModel.interval`).
"""

from __future__ import annotations

import enum
import math
from collections.abc import Sequence
from dataclasses import dataclass

from omnia.plugins.reviewing.word_mastery.stages.memory import DEFAULT_DECAY, Recall

#: FSRS-6's default parameters (Anki's, before a preset is optimised).
DEFAULT_WEIGHTS: tuple[float, ...] = (
    0.212,
    1.2931,
    2.3065,
    8.2956,
    6.4133,
    0.8334,
    3.0194,
    0.001,
    1.8722,
    0.1666,
    0.796,
    1.4835,
    0.0614,
    0.2629,
    1.6483,
    0.6014,
    1.8729,
    0.5425,
    0.0912,
    0.0658,
    0.1542,
)
#: What FSRS-6 adds to an older set: FSRS-5 (19) lacks the short-term power and the decay,
#: FSRS-4.5 (17) the short-term step too. Each is filled so it changes nothing, with the decay
#: those versions used.
_FILL = {19: (0.0, DEFAULT_DECAY), 17: (0.0, 0.0, 0.0, DEFAULT_DECAY)}
#: The shortest and longest stability FSRS keeps, in days (fsrs-rs's ``S_MIN``/``S_MAX``).
_S_MIN = 0.001
_S_MAX = 36_500.0
#: Anki's default learning and relearning steps, in minutes.
_LEARNING_STEPS = (1.0, 10.0)
_RELEARNING_STEPS = (10.0,)


class Grade(enum.IntEnum):
    """An answer's grade, as Anki's four buttons give it (FSRS's rating)."""

    AGAIN = 1
    HARD = 2
    GOOD = 3
    EASY = 4


@dataclass(frozen=True)
class Scheduling:
    """What a card's options preset says about its reviews (FSRS-6's defaults otherwise).

    Attributes:
        weights: The 21 FSRS-6 parameters.
        desired_retention: The recall each interval is set to end on (0..1).
        maximum_interval: The longest interval, in days.
        learning_steps: A new card's learning steps, in minutes (Anki's default: 1m 10m).
        relearning_steps: A lapsed card's relearning steps, in minutes (Anki's default: 10m).
        short_term: Whether FSRS may keep a card with no (re)learning steps waiting under half
            a day; Anki allows it only when the preset's own parameters hold a positive ``w17``
            and ``w18`` (none before it is optimised, so not then).
    """

    weights: tuple[float, ...] = DEFAULT_WEIGHTS
    desired_retention: float = 0.9
    maximum_interval: int = 36_500
    learning_steps: tuple[float, ...] = _LEARNING_STEPS
    relearning_steps: tuple[float, ...] = _RELEARNING_STEPS
    short_term: bool = True

    @classmethod
    def of(
        cls,
        *,
        params: Sequence[float],
        desired_retention: float,
        maximum_interval: int,
        learning_steps: Sequence[float],
        relearning_steps: Sequence[float],
    ) -> Scheduling:
        """Read a preset leniently: anything missing or out of range is the default.

        A step that is not a positive number of minutes is left out (Anki stores none).
        """
        d = cls()
        weights = tuple(float(value) for value in params)
        if len(weights) == 17:
            weights = _converted_legacy(weights)
        weights = weights + _FILL.get(len(weights), ())
        retention = float(desired_retention or 0)
        return cls(
            weights=weights if len(weights) == len(DEFAULT_WEIGHTS) else d.weights,
            desired_retention=retention if 0.5 < retention < 1 else d.desired_retention,
            maximum_interval=(
                int(maximum_interval) if maximum_interval > 0 else d.maximum_interval
            ),
            learning_steps=_steps(learning_steps),
            relearning_steps=_steps(relearning_steps),
            short_term=len(params) >= 19 and params[17] > 0 and params[18] > 0,
        )

    @property
    def decay(self) -> float:
        """The forgetting curve's decay (positive)."""
        decay = abs(self.weights[20])
        return decay if decay > 0 else DEFAULT_DECAY


@dataclass(frozen=True)
class MemoryState:
    """A card's FSRS memory: stability ``S`` in days and difficulty ``D`` (1..10)."""

    stability: float
    difficulty: float


class FsrsModel:
    """FSRS for all four grades, on one preset's :class:`Scheduling` (see the module docstring)."""

    def __init__(self, scheduling: Scheduling) -> None:
        self._s = scheduling
        self._w = scheduling.weights

    def first(self, grade: Grade) -> MemoryState:
        """A new card's memory after its first answer."""
        stability = _clamp_stability(self._w[grade - 1])
        return MemoryState(stability, _clamp(self._initial_difficulty(grade)))

    def same_day(self, state: MemoryState, grade: Grade) -> MemoryState:
        """After an answer the same day as the one before (a learning step)."""
        w = self._w
        growth = math.exp(w[17] * (grade - 3 + w[18])) * state.stability ** -w[19]
        if grade >= Grade.GOOD:
            growth = max(growth, 1.0)
        return MemoryState(
            _clamp_stability(state.stability * growth),
            self._next_difficulty(state, grade),
        )

    def review(
        self, state: MemoryState, retrievability: float, grade: Grade
    ) -> MemoryState:
        """After an answer a day or more on, when the card's recall was ``retrievability``."""
        if grade is Grade.AGAIN:
            stability = self._forgotten(state, retrievability)
        else:
            stability = self._recalled(state, retrievability, grade)
        return MemoryState(
            _clamp_stability(stability), self._next_difficulty(state, grade)
        )

    def days(self, stability: float) -> float:
        """When recall falls to the desired retention, in days, unrounded (fsrs-rs's interval)."""
        decay = self._s.decay
        factor = 0.9 ** (-1.0 / decay) - 1.0
        days: float = (
            stability / factor * (self._s.desired_retention ** (-1.0 / decay) - 1.0)
        )
        return days

    def interval(self, stability: float) -> int:
        """The whole days until the next review: :meth:`days` rounded, within the bounds."""
        return max(1, min(self._s.maximum_interval, round(self.days(stability))))

    def retrievability(self, stability: float, elapsed_days: float) -> float:
        """The chance of recall ``elapsed_days`` after a review that left ``stability``."""
        return Recall(stability, elapsed_days, self._s.decay).retrievability

    def _recalled(
        self, state: MemoryState, retrievability: float, grade: Grade
    ) -> float:
        w = self._w
        s, d = state.stability, state.difficulty
        penalty = w[15] if grade is Grade.HARD else 1.0
        bonus = w[16] if grade is Grade.EASY else 1.0
        growth: float = (
            math.exp(w[8])
            * (11 - d)
            * s ** -w[9]
            * (math.exp(w[10] * (1 - retrievability)) - 1)
            * penalty
            * bonus
        )
        return s * (1 + growth)

    def _forgotten(self, state: MemoryState, retrievability: float) -> float:
        """A lapse's stability: never above what a same-day Again would leave."""
        w = self._w
        s, d = state.stability, state.difficulty
        long_term: float = (
            w[11]
            * d ** -w[12]
            * ((s + 1) ** w[13] - 1)
            * math.exp(w[14] * (1 - retrievability))
        )
        return min(long_term, s / math.exp(w[17] * w[18]))

    def _initial_difficulty(self, grade: Grade) -> float:
        w = self._w
        return w[4] - math.exp(w[5] * (grade - 1)) + 1

    def _next_difficulty(self, state: MemoryState, grade: Grade) -> float:
        """``D`` moved by the grade (damped near 10), then pulled toward an Easy start.

        FSRS reverts toward the Easy start as computed, below 1 as it is by default; only the
        result is kept within 1..10.
        """
        w = self._w
        d = state.difficulty
        moved = d + (10 - d) * (-w[6] * (grade - 3)) / 9
        target = self._initial_difficulty(Grade.EASY)
        return _clamp(w[7] * target + (1 - w[7]) * moved)


def _converted_legacy(weights: tuple[float, ...]) -> tuple[float, ...]:
    """A 17-value (FSRS-4.5) set with its difficulty start rewritten in FSRS-5's form.

    FSRS-4.5 starts difficulty at ``w4 - (G - 3) * w5``, a line; FSRS-5 at
    ``w4 - e^(w5 * (G - 1)) + 1``. Read unconverted, an old set's first Good lands at the
    floor of 1. This is fsrs-rs's own conversion (5.1.0, ``check_and_fill_parameters``).
    """
    w = list(weights)
    w[4] += 2 * w[5]
    w[5] = math.log(3 * w[5] + 1) / 3
    w[6] += 0.5
    return tuple(w)


def _steps(minutes: Sequence[float]) -> tuple[float, ...]:
    return tuple(float(step) for step in minutes if float(step) > 0)


def _clamp(difficulty: float) -> float:
    return max(1.0, min(10.0, difficulty))


def _clamp_stability(stability: float) -> float:
    return max(_S_MIN, min(_S_MAX, stability))
