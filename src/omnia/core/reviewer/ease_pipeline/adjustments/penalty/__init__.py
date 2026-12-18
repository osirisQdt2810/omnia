"""Penalties: adjustments that lower a grader's score (:class:`HelpPenalty`).

Pure: no ``aqt``/``anki`` import.
"""

from omnia.core.reviewer.ease_pipeline.adjustments.penalty.help import (
    HelpPenalty,
)

__all__ = ["HelpPenalty"]
