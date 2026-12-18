"""The fold: a requested ease through the ordered graders and rules, and its record.

Modules:

- ``measured``: :class:`MeasuredEase`, an ease a grader read off the answer, and the eases'
  range and names.
- ``decision``: :class:`EaseStep` and :class:`EaseDecision`, what each entry did and the outcome.
- ``folder``: :func:`fold_ease` / :func:`trace_ease`, the fold itself (ADR-094, ADR-104).

Pure: no ``aqt``/``anki`` import.
"""

from omnia.core.reviewer.ease_pipeline.fold.decision import EaseDecision, EaseStep
from omnia.core.reviewer.ease_pipeline.fold.folder import (
    EaseTransformer,
    fold_ease,
    trace_ease,
)
from omnia.core.reviewer.ease_pipeline.fold.measured import (
    EASE_MAX,
    EASE_MIN,
    EASE_NAMES,
    MeasuredEase,
)

__all__ = [
    "EASE_MAX",
    "EASE_MIN",
    "EASE_NAMES",
    "EaseDecision",
    "EaseStep",
    "EaseTransformer",
    "MeasuredEase",
    "fold_ease",
    "trace_ease",
]
