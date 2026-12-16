"""What the graders say about the card on screen, and where each sits in the pipeline.

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Any, Optional

from omnia.core.reviewer.ease_pipeline.sources import GradeSource


@dataclass(frozen=True)
class GraderStatus:
    """What one grading feature says about the card on screen, for the learner to read.

    Attributes:
        plugin_id: The describing feature.
        name: Its display name, e.g. ``"Overdue Guard"``.
        label: A one-word token for a compact summary, e.g. ``"Overdue"``.
        state: Short state, e.g. ``"on"``, ``"measured: Good"``, ``"overdue → Hard"``.
        reason: One line saying why, e.g. ``"12 days late on a 10-day interval"``.
        applies: False when the feature is on but will not touch this card (no typing box,
            not overdue, paused); a display lists it dimmed and leaves it out of a summary.
        presses: The ease this feature presses on the learner's behalf (Auto Flip's timed
            Good), or None for a feature that only rewrites a press. It is the "requested" ease
            of the fold rather than a step of it, so the pipeline could not otherwise say who
            chose it.
        intervals: The interval, in seconds, the card will really wait when it is FINALLY
            graded at an ease, for the eases where this feature changes Anki's schedule after
            the answer, as ``(ease, seconds)`` pairs (Overdue Guard's cap on a late Hard:
            ``((2, 12 * 86_400),)``). Empty when it changes none; a display shows Anki's own
            interval for every other ease. Pairs rather than a dict keep the status frozen and
            hashable; read them by ease with :meth:`intervals_by_ease`.
        bands: The score bands a measuring grader grades by, in words ("Again < 50% ≤ Hard <
            80% ≤ Good < 95% ≤ Easy"), for Grading Status' tip; ``""``: none.
    """

    plugin_id: str
    name: str
    label: str
    state: str
    reason: str = ""
    applies: bool = True
    presses: Optional[int] = None
    intervals: tuple[tuple[int, int], ...] = ()
    bands: str = ""

    @staticmethod
    def reaches(score: float, cutoff: float) -> bool:
        """Whether ``score`` is at or above ``cutoff``: a band's cutoff is inclusive.

        Compared at four decimals, so float dust never drops a perfect score below a cutoff
        of 1.0 (``0.99999999`` reaches it; ``0.999`` does not): an Easy band from 100% is
        "a perfect score only".
        """
        return round(score, 4) >= round(cutoff, 4)

    @staticmethod
    def band_words(lowest: str, steps: Sequence[tuple[float, str]]) -> str:
        """The bands a score falls into, in words: ``"Again < 50% ≤ Hard < 80% ≤ Good"``.

        Args:
            lowest: The grade below the first cutoff.
            steps: ``(cutoff, grade)`` low to high: a score at or above ``cutoff`` gets
                ``grade`` (until the next cutoff).
        """
        words = lowest
        for cutoff, grade in steps:
            words += f" < {cutoff * 100:g}% ≤ {grade}"
        return words

    def intervals_by_ease(self) -> dict[int, int]:
        """:attr:`intervals` keyed by ease, in a fresh dict the caller may change."""
        return dict(self.intervals)


# A describer: ``(card) -> GraderStatus | None`` (None: nothing to say about this card).
GraderDescriber = Callable[[Any], Optional[GraderStatus]]


@dataclass(frozen=True)
class GraderSlot:
    """One grading feature's place in the pipeline, card-independent (ADR-028, ADR-094).

    What :meth:`EasePipeline.grader_order` reports, so something outside the reviewer (the
    Assistant's facts sheet, Grading Status' order page) can say which graders run and in what
    order without holding a card or a callable.

    Attributes:
        plugin_id: The registering feature.
        priority: Where it runs now (the learner's order, else its own); lower runs earlier.
        default_priority: Where it registered itself to run.
        transforms: True when it changes the grade; False for a feature that only describes
            what it does (Auto Flip presses a button instead).
        rule: A rule of thumb (Overdue Guard), folding over the running ease; False for a
            grader, which measures the answer.
        measures: What a grader can measure (empty for a rule, or a describer).
    """

    plugin_id: str
    priority: int
    default_priority: int
    transforms: bool
    rule: bool = False
    measures: frozenset[GradeSource] = frozenset()
