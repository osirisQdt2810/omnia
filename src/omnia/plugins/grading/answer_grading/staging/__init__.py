"""Answer Grading's staging: what each card on screen was measured at, until it is answered.

Modules:

- ``grades``: :class:`StagedGrades`, the typed and the choice grade per card (a choice wins).

Pure: no ``aqt``/``anki`` import.
"""

from omnia.plugins.grading.answer_grading.staging.grades import StagedGrades

__all__ = ["StagedGrades"]
