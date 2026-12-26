"""A lesson's ideas, what each came to, and the grade they give the card.

- ``idea``: :class:`Idea`, one idea as the card's page reports it.
- ``mark``: :class:`IdeaMark`, what one idea came to: right or wrong, its ticks and the
  :class:`TeacherNote` on a free answer, and its grade.
- ``words``: :class:`WordsSaid`, an answer said again compared word by word.
- ``showing``: :class:`LessonWalk`, the ideas and marks of one showing of the card.
- ``lowest``: :class:`LessonMark`, the card's grade: its lowest idea's.

Pure: no ``aqt``/``anki`` import.
"""

from omnia.plugins.samples.sample.shared_features.lesson_walk.marking.idea import Idea
from omnia.plugins.samples.sample.shared_features.lesson_walk.marking.lowest import (
    LessonMark,
)
from omnia.plugins.samples.sample.shared_features.lesson_walk.marking.mark import (
    IdeaMark,
    TeacherNote,
)
from omnia.plugins.samples.sample.shared_features.lesson_walk.marking.showing import (
    LessonWalk,
)
from omnia.plugins.samples.sample.shared_features.lesson_walk.marking.words import (
    WordsSaid,
)

__all__ = [
    "Idea",
    "IdeaMark",
    "LessonMark",
    "LessonWalk",
    "TeacherNote",
    "WordsSaid",
]
