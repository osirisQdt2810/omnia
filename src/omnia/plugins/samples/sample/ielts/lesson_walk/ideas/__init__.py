"""A lesson's ideas, what each came to, and the grade they give the card.

- ``idea``: :class:`Idea`, one idea as the card's page reports it.
- ``mark``: :class:`IdeaMark`, what one idea came to: right or wrong, and its grade.
- ``showing``: :class:`LessonWalk`, the ideas and marks of one showing of the card.
- ``lowest``: :class:`LessonMark`, the card's grade: its lowest idea's.

Pure: no ``aqt``/``anki`` import.
"""

from omnia.plugins.samples.sample.ielts.lesson_walk.ideas.idea import Idea
from omnia.plugins.samples.sample.ielts.lesson_walk.ideas.lowest import LessonMark
from omnia.plugins.samples.sample.ielts.lesson_walk.ideas.mark import IdeaMark
from omnia.plugins.samples.sample.ielts.lesson_walk.ideas.showing import LessonWalk

__all__ = ["Idea", "IdeaMark", "LessonMark", "LessonWalk"]
