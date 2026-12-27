"""What Omnia writes about a scene's lines (pure).

- ``said``: :class:`SpokenIpa`, how each word is said, from the dictionary shipped with Omnia.
- ``questions``: :class:`QuestionWriter`, the questions about a scene and what a chat opens with,
  written by a text model and checked.
"""

from __future__ import annotations

from omnia.plugins.samples.sample.movie_listening.scene.writing.questions import (
    Asked,
    QuestionWriter,
    SceneText,
)
from omnia.plugins.samples.sample.movie_listening.scene.writing.said import SpokenIpa

__all__ = ["Asked", "QuestionWriter", "SceneText", "SpokenIpa"]
