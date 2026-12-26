"""The reviewer ease pipeline (ADR-003, ADR-094, ADR-104).

``Reviewer._answerCard`` is wrapped **exactly once**. Features that change the graded ease
register a *transformer* ``(card, ease, *, apply) -> MeasuredEase | int | None`` at a priority,
and the requested ease is folded through them in priority order, so features compose
deterministically instead of fighting over the monkeypatch.

Transformers come in two kinds. A **grader** measures the answer (a typed answer, a choice, a
spoken one) and returns a :class:`MeasuredEase` carrying its score and its
:class:`GradeSource`; it declares what it can measure when it registers. A **rule** of thumb
lowers a grade it has reason to doubt (an overdue card) and weighs a measured grade by its
source: evidence of recall beats a guess from the calendar. When the answer is folded, the
graders run top to bottom and each one that measured replaces the grade so far, so the last
measuring grader wins (ADR-104); rules always fold, at their own position (:mod:`.fold`). The learner may reorder them (:meth:`EasePipeline.set_order_overrides`,
per note type too); the pipeline never reads where that order is kept.

A feature that HELPED the answer (a hint), or asked a harder question (a Level-2 round), does not
touch a grade either: it declares an adjustment for the showing on screen, a penalty or a reward
limited to the sources it applies to (:meth:`EasePipeline.declare`, :mod:`.adjustments`). Each
grader hands its own score to :meth:`EasePipeline.adjust` and grades what comes back,
``R + (1 − R)(1 − P)·s``, by its own bands (ADR-112). Neither learns who the other is.

The pipeline also EXPLAINS itself, because a learner running several graders cannot tell
which of them changed a card's grade. A feature may register a *describer*
``(card) -> GraderStatus | None`` saying what it will do to the card on screen;
:meth:`EasePipeline.describe_all` lists them in the order the grade is decided, and every fold
is traced (:func:`trace_ease`) into an :class:`EaseDecision` naming the entries that spoke, its
source and each grader's adjustments, so the last real answer can be reported as "graded Hard by Overdue
Guard". A feature whose description changes after the card is drawn calls
:meth:`EasePipeline.announce_status_change`; whoever displays the descriptions listens.

Modules:

- ``sources``: Pure: :class:`GradeSource`, what a grade was read off.
- ``showing``: Pure: :class:`Showing`, one showing of a card.
- ``adjustments``: Pure: the penalties and rewards declared per showing, applied per grader.
- ``fold``: Pure: the fold (:func:`trace_ease`), its trace and :class:`MeasuredEase`.
- ``marks``: Pure: :class:`AnswerMarks`, one given answer graded for a feature that asks a card in
  steps.
- ``status``: Pure: what a grader says about a card (:class:`GraderStatus`) and its place.
- ``seam``: :class:`EasePipeline`, the thin Anki glue that owns the single patch.
"""

from omnia.core.reviewer.ease_pipeline.adjustments import (
    AdjustedScore,
    Adjustment,
    AdjustmentCombiner,
    AdjustmentDeclarations,
    AdjustmentTotals,
    DifficultyReward,
    HelpPenalty,
)
from omnia.core.reviewer.ease_pipeline.fold import (
    EASE_MAX,
    EASE_MIN,
    EASE_NAMES,
    EaseDecision,
    EaseStep,
    EaseTransformer,
    MeasuredEase,
    fold_ease,
    trace_ease,
)
from omnia.core.reviewer.ease_pipeline.marks import ANSWER_MARKS, AnswerMarks
from omnia.core.reviewer.ease_pipeline.seam import EasePipeline
from omnia.core.reviewer.ease_pipeline.showing import Showing
from omnia.core.reviewer.ease_pipeline.sources import GradeSource
from omnia.core.reviewer.ease_pipeline.status import (
    GraderDescriber,
    GraderSlot,
    GraderStatus,
)

__all__ = [
    "ANSWER_MARKS",
    "EASE_MAX",
    "EASE_MIN",
    "EASE_NAMES",
    "AdjustedScore",
    "Adjustment",
    "AdjustmentCombiner",
    "AdjustmentDeclarations",
    "AdjustmentTotals",
    "AnswerMarks",
    "DifficultyReward",
    "EaseDecision",
    "EasePipeline",
    "EaseStep",
    "EaseTransformer",
    "GradeSource",
    "GraderDescriber",
    "GraderSlot",
    "GraderStatus",
    "HelpPenalty",
    "MeasuredEase",
    "Showing",
    "fold_ease",
    "trace_ease",
]
