"""FSRS, for a card answered Good every time: its stability, its recall and its next interval.

Pure: no ``aqt``/``anki`` imports. The journey preview (:mod:`.simulation`) walks one card
forward review by review, as if every answer was Good, and needs what FSRS says at each one.
These are FSRS-6's formulas for a Good answer (Anki 25.07+); a preset that holds FSRS-5 or
FSRS-4.5 parameters is read as FSRS-6 with the parts those versions lack switched off. The
forgetting curve is the one Memory Stages reads a card's memory with
(:class:`~omnia.plugins.reviewing.word_mastery.stages.memory.Recall`).

* first Good: ``S = w2``, ``D = w4 - e^(2*w5) + 1`` (a FSRS-4.5 set's ``w4..w6`` are converted
  to this form first, as fsrs-rs converts them);
* a same-day (learning) step: ``S *= max(1, e^(w17*w18) * S^-w19)``;
* a review a day or more later, with recall ``R``:
  ``S *= 1 + e^w8 * (11 - D) * S^-w9 * (e^(w10*(1 - R)) - 1)``;
* every Good pulls ``D`` toward ``D0(Easy)`` by ``w7``;
* the next interval is when recall falls to the desired retention:
  ``I = S / factor * (retention^(-1/decay) - 1)``, rounded, within ``1..maximum interval``.
"""

from __future__ import annotations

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
_GOOD = 3
_EASY = 4


@dataclass(frozen=True)
class Scheduling:
    """What a card's options preset says about its reviews (FSRS-6's defaults otherwise).

    Attributes:
        weights: The 21 FSRS-6 parameters.
        desired_retention: The recall each interval is set to end on (0..1).
        maximum_interval: The longest interval, in days.
        learning_steps: How many learning steps a new card goes through (Anki: 1m 10m = 2).
    """

    weights: tuple[float, ...] = DEFAULT_WEIGHTS
    desired_retention: float = 0.9
    maximum_interval: int = 36_500
    learning_steps: int = 2

    @classmethod
    def of(
        cls,
        *,
        params: Sequence[float],
        desired_retention: float,
        maximum_interval: int,
        learning_steps: int,
    ) -> Scheduling:
        """Read a preset leniently: anything missing or out of range is the default."""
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
            learning_steps=max(0, int(learning_steps)),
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
    """FSRS for Good answers, on one preset's :class:`Scheduling`."""

    def __init__(self, scheduling: Scheduling) -> None:
        self._s = scheduling
        self._w = scheduling.weights

    def first(self) -> MemoryState:
        """A new card's memory after its first Good."""
        return MemoryState(max(self._w[2], 0.001), self._initial_difficulty(_GOOD))

    def same_day(self, state: MemoryState) -> MemoryState:
        """After a Good on a learning step, the same day."""
        w = self._w
        growth = math.exp(w[17] * (_GOOD - 3 + w[18])) * state.stability ** -w[19]
        return MemoryState(
            state.stability * max(growth, 1.0), self._next_difficulty(state)
        )

    def review(self, state: MemoryState, retrievability: float) -> MemoryState:
        """After a Good at a review where the card's recall was ``retrievability``."""
        w = self._w
        s, d = state.stability, state.difficulty
        growth = (
            math.exp(w[8])
            * (11 - d)
            * s ** -w[9]
            * (math.exp(w[10] * (1 - retrievability)) - 1)
        )
        return MemoryState(s * (1 + growth), self._next_difficulty(state))

    def interval(self, stability: float) -> int:
        """The days until the next review: recall falls to the desired retention then."""
        decay = self._s.decay
        factor = 0.9 ** (-1.0 / decay) - 1.0
        days: float = (
            stability / factor * (self._s.desired_retention ** (-1.0 / decay) - 1.0)
        )
        return max(1, min(self._s.maximum_interval, round(days)))

    def retrievability(self, stability: float, elapsed_days: float) -> float:
        """The chance of recall ``elapsed_days`` after a review that left ``stability``."""
        return Recall(stability, elapsed_days, self._s.decay).retrievability

    def _initial_difficulty(self, grade: int) -> float:
        return _clamp(self._raw_initial_difficulty(grade))

    def _raw_initial_difficulty(self, grade: int) -> float:
        w = self._w
        return w[4] - math.exp(w[5] * (grade - 1)) + 1

    def _next_difficulty(self, state: MemoryState) -> float:
        """Good moves ``D`` by nothing; mean reversion pulls it toward an Easy start.

        FSRS reverts toward the Easy start as computed, below 1 as it is by default; only the
        result is kept within 1..10.
        """
        w = self._w
        target = self._raw_initial_difficulty(_EASY)
        return _clamp(w[7] * target + (1 - w[7]) * state.difficulty)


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


def _clamp(difficulty: float) -> float:
    return max(1.0, min(10.0, difficulty))
