"""The fold: a requested ease through the ordered graders and rules, traced step by step.

The rule (ADR-094, amended by ADR-104), over the entries in their effective priority order,
top to bottom like a pipeline:

* a **grader** measures the answer and returns a :class:`MeasuredEase` (or None: it measured
  nothing, and the grade so far passes on untouched). Every grader is called, and one that
  measured REPLACES the grade so far: the last measuring grader in the order wins;
* a **rule** of thumb (Overdue Guard) is always called, at its own position, and folds over the
  running ease: the press, or the grade measured before it;
* an entry that raises is logged and skipped: the grade falls back to the next one, or the
  press.

Pure: no ``aqt``/``anki`` import. :class:`~..seam.EasePipeline` is the Anki glue that calls it.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from typing import Any, Optional

from omnia.core.reviewer.ease_pipeline.fold.decision import EaseDecision, EaseStep
from omnia.core.reviewer.ease_pipeline.fold.measured import (
    EASE_MAX,
    EASE_MIN,
    MeasuredEase,
)

# An ease transformer: ``(card, ease, *, apply) -> MeasuredEase | int | None`` (None: pass the
# running ease on unchanged). ``apply`` tells the real grade (True) from a non-destructive
# preview (False, display_interval's label): a preview must never consume staged state.
EaseTransformer = Callable[..., Optional[int]]


@dataclass(order=True)
class _Entry:
    """One registered transformer, at its effective priority for the card being folded."""

    priority: int
    plugin_id: str
    # Sorting compares (priority, plugin_id) only; never the callable (functions aren't
    # orderable, and plugin_id is unique anyway — this just makes the tie-break explicit).
    fn: EaseTransformer = field(compare=False)
    #: A rule of thumb, folding over the running ease. False: a grader, whose measurement
    #: replaces the grade so far. Both are always called.
    rule: bool = field(default=False, compare=False)


def fold_ease(
    card: Any,
    requested: int,
    entries: Sequence[_Entry],
    *,
    apply: bool = True,
    ease_max: int = EASE_MAX,
) -> int:
    """Fold ``requested`` through ``entries`` and return the ease (see :func:`trace_ease`)."""
    return trace_ease(card, requested, entries, apply=apply, ease_max=ease_max).final


def trace_ease(
    card: Any,
    requested: int,
    entries: Sequence[_Entry],
    *,
    apply: bool = True,
    ease_max: int = EASE_MAX,
) -> EaseDecision:
    """Fold ``requested`` through ``entries`` (already in order), recording each step.

    See the module docstring for the rule. Results are clamped to ``1..ease_max`` so a
    misbehaving entry can't produce an invalid ease (``ease_max`` is the card's real
    answer-button count when the caller knows it — a learning card shows only 3 buttons).
    ``apply`` is handed to every entry: a preview (False) must not consume staged state.

    A rule handing back the very :class:`MeasuredEase` it received measured nothing itself: its
    step is not ``measured``, so :attr:`EaseDecision.decided_by` does not credit it.
    """
    ease = requested
    steps: list[EaseStep] = []
    for entry in entries:
        try:
            result = entry.fn(card, ease, apply=apply)
        except Exception:
            from omnia.core.components.logs import get_logger

            get_logger().exception("ease pipeline: %s failed", entry.plugin_id)
            continue
        if result is None:
            continue
        before = int(ease)
        clamped = max(EASE_MIN, min(ease_max, int(result)))
        reading = result if isinstance(result, MeasuredEase) else None
        fresh = reading is not None and reading is not ease
        if reading is not None:
            ease = MeasuredEase(clamped, reading.score, reading.source)
        else:
            ease = clamped
        steps.append(
            EaseStep(
                entry.plugin_id,
                before,
                clamped,
                fresh,
                reading.score if fresh and reading is not None else None,
                reading.source if fresh and reading is not None else None,
                # The score before deductions, only when it paid some.
                (
                    reading.raw
                    if fresh and reading is not None and reading.deductions
                    else None
                ),
                reading.deductions if fresh and reading is not None else (),
                reading.raw_label if fresh and reading is not None else None,
                reading.adjusted if fresh and reading is not None else None,
            )
        )
    return EaseDecision(getattr(card, "id", None), requested, int(ease), tuple(steps))
