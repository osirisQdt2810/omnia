"""Where a grading feature sits in the pipeline: :class:`GraderSlot`.

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

from dataclasses import dataclass

from omnia.core.reviewer.ease_pipeline.sources import GradeSource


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
