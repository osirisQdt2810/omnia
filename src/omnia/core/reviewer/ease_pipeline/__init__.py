"""The reviewer ease pipeline (ADR-003).

``Reviewer._answerCard`` is wrapped **exactly once**. Features that change the graded ease
register an ordered *ease transformer* ``(card, ease) -> ease | None`` (return None to leave
the ease unchanged). When a card is answered, the requested ease is folded through every
registered transformer in ascending ``priority`` order, so features compose deterministically
instead of fighting over the monkeypatch.

Transformers come in two kinds. Some *measure* the recall — typed_accuracy reads the grade
off how much of the typed answer was right — and return a :class:`MeasuredEase` carrying that
score. Others apply a rule of thumb — overdue_guard lowers a late card because lateness suggests
a weaker memory — and weigh the measured score they are handed against their own trust mark:
evidence of recall beats a guess from the calendar. FSRS learns from the grades it is given, so
a rule overriding a measurement teaches it something false. That is also the grading order:
the measuring graders run first (lower priority), the rules of thumb after them.

The pipeline also EXPLAINS itself, because a learner running several graders cannot tell
which of them changed a card's grade. A feature may register a *describer*
``(card) -> GraderStatus | None`` saying what it will do to the card on screen;
:meth:`EasePipeline.describe_all` lists them in priority order, and every fold is traced
(:func:`trace_ease`) into an :class:`EaseDecision` naming the transformers that spoke, so the
last real answer can be reported as "graded Hard by Overdue Guard". A feature whose description
changes after the card is drawn (a grade measured late) calls
:meth:`EasePipeline.announce_status_change`; whoever displays the descriptions listens. The
pipeline never learns who describes or who listens.

A measuring grader may also let other features ADJUST its score before it maps the score to a
band (ADR-092): a *score adjuster* ``(card, score) -> score | None`` is registered with
:meth:`EasePipeline.add_score_adjuster`, and the grader folds every one through
:meth:`EasePipeline.adjust_score`. Memory Stages lowers a score answered with a hint this way;
the graders never learn who adjusts, or why.

Modules:

- ``fold``: Pure: the fold (:func:`trace_ease`), its trace and :class:`MeasuredEase`.
- ``status``: Pure: what a grader says about a card (:class:`GraderStatus`) and its place.
- ``seam``: :class:`EasePipeline`, the thin Anki glue that owns the single patch.
"""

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
from omnia.core.reviewer.ease_pipeline.seam import EasePipeline, ScoreAdjuster
from omnia.core.reviewer.ease_pipeline.status import (
    GraderDescriber,
    GraderSlot,
    GraderStatus,
)

__all__ = [
    "EASE_MAX",
    "EASE_MIN",
    "EASE_NAMES",
    "EaseDecision",
    "EasePipeline",
    "EaseStep",
    "EaseTransformer",
    "GraderDescriber",
    "GraderSlot",
    "GraderStatus",
    "MeasuredEase",
    "ScoreAdjuster",
    "fold_ease",
    "trace_ease",
]
