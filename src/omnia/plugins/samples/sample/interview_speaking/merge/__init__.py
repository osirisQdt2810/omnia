"""Folding Interview Speaking notes made before 1.6.0 into one note per question.

- ``plan``: :class:`InterviewMergePlan`, which old note goes into which question note (pure).
- ``applier``: :class:`InterviewMerge`, the dry run and the write, as one undo step.
"""

from __future__ import annotations

from omnia.plugins.samples.sample.interview_speaking.merge.applier import (
    NOTE_TYPE,
    InterviewMerge,
    InterviewMergeError,
)
from omnia.plugins.samples.sample.interview_speaking.merge.plan import (
    MERGED_TAG,
    InterviewMergePlan,
    Merge,
    MergeNote,
    Skip,
)

__all__ = [
    "MERGED_TAG",
    "NOTE_TYPE",
    "InterviewMerge",
    "InterviewMergeError",
    "InterviewMergePlan",
    "Merge",
    "MergeNote",
    "Skip",
]
