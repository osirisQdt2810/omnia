"""Idea by Idea's reviewer glue: the steps, the page's messages, the grade.

Modules:

- ``walker``: :class:`LessonReviewer`, the claim, the page's messages and the walk (glue).
- ``steps``: :class:`IdeaSteps`, the idea on screen as the reviewing plugins see it.
- ``page``: :class:`LessonPage`, what the page is told (pure).
- ``judge``: :class:`IdeaJudge`, what an answer comes to, by its kind (pure).
- ``answers``: :class:`IdeaAnswers`, the answers kept, and a teacher's note on the free ones (pure).
- ``held``: :class:`HeldAnswer`, a long answer heard until its page ends it (pure).
- ``grader``: :class:`LessonGrader`, the card's grade from its ideas, and its words.
"""

from omnia.plugins.samples.sample.shared_features.lesson_walk.reviewer.walker import (
    LessonReviewer,
)

__all__ = ["LessonReviewer"]
