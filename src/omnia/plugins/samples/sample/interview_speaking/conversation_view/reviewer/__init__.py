"""Conversation View's reviewer glue: the button, the panel's handlers, progress, practice, links.

Modules:

- ``panel``: :class:`ThreadReviewer`, the button per card and the ``load`` handler (glue).
- ``progress``: :class:`ProgressReader`, each note's cards and what Study Path says of it (glue).
- ``practice``: :class:`PracticeRun`, the practice run on Voice Answer's spoken practice (glue).
- ``links``: :class:`TopicLinks`, where a topic chip and a Learn deck link lead (glue).
"""

from omnia.plugins.samples.sample.interview_speaking.conversation_view.reviewer.panel import (
    ThreadReviewer,
)

__all__ = ["ThreadReviewer"]
