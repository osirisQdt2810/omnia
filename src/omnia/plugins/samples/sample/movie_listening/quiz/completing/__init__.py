"""Scenes added before the card asked questions get what they lack.

Three fields may be empty on them: ``IPA``, ``Quiz`` and ``Talk``. Only these are written, only where
they are empty, as one undo step; everything else of the note is the learner's.

- ``older``: :class:`OlderScenes`, the scenes that lack something, and the one write.
- ``job``: :class:`CompletingJob`, the work off the Qt thread (pure).
- ``service``: :class:`CompletingService`, what the window asks.
"""

from __future__ import annotations

from omnia.plugins.samples.sample.movie_listening.quiz.completing.job import (
    Completed,
    CompletingJob,
)
from omnia.plugins.samples.sample.movie_listening.quiz.completing.older import (
    OlderScene,
    OlderScenes,
)
from omnia.plugins.samples.sample.movie_listening.quiz.completing.service import (
    CompletingService,
)

__all__ = [
    "Completed",
    "CompletingJob",
    "CompletingService",
    "OlderScene",
    "OlderScenes",
]
