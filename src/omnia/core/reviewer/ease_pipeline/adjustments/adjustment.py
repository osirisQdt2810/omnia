"""One change a feature declares to a showing's scores: the :class:`Adjustment` interface.

A feature that makes a question easier (a hint) or harder (a Level-2 round) does not touch a
grade. It declares an adjustment for the showing on screen: a value 0..1, the sources it applies
to, and the words Grading Status shows it by. Each grader then asks the pipeline to adjust the
score IT measured, and gets back only the adjustments declared for its own source
(:meth:`EasePipeline.adjust`). Whether an adjustment lowers or lifts a score is the subclass's
business: it adds its value to the total it belongs to (:meth:`Adjustment.combine_into`).

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

import dataclasses
from abc import ABC, abstractmethod
from collections.abc import Iterable
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

from omnia.core.reviewer.ease_pipeline.sources import GradeSource

if TYPE_CHECKING:
    from omnia.core.reviewer.ease_pipeline.adjustments.combiner import AdjustmentTotals


@dataclass(frozen=True)
class Adjustment(ABC):
    """A penalty or a reward one feature declares for one showing.

    Attributes:
        value: How much, 0..1 (clamped).
        sources: The kinds of answer it applies to; a grader measuring another kind never
            sees it (a spoken-answer penalty never costs a click).
        label: What Grading Status calls it (a ``Text``: ``"hint"``, ``"Level 2"``).
        owner: The declaring feature's id, stamped when it is declared.
    """

    value: float
    sources: frozenset[GradeSource]
    label: Any
    owner: str = ""

    def __post_init__(self) -> None:
        # Frozen: normalised in place, once, as it is built.
        object.__setattr__(self, "value", max(0.0, min(1.0, float(self.value))))
        object.__setattr__(self, "sources", self._sources(self.sources))

    @staticmethod
    def _sources(sources: Iterable[Any]) -> frozenset[GradeSource]:
        return frozenset(GradeSource(source) for source in sources)

    def applies_to(self, source: GradeSource) -> bool:
        """Whether a score measured off ``source`` takes this adjustment."""
        return source in self.sources

    def owned_by(self, owner: str) -> Adjustment:
        """This adjustment, as declared by ``owner``."""
        return dataclasses.replace(self, owner=owner)

    @abstractmethod
    def combine_into(self, totals: AdjustmentTotals) -> None:
        """Add this adjustment's value to the total it belongs to (penalty or reward)."""
