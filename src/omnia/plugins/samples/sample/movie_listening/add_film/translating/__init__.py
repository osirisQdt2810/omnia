"""What a text model writes for a film: the Vietnamese it does not bring, and its scenes' names.
Pure.

- ``translator``: :class:`LineTranslator`, the lines asked for in batches, each answer put back by
  its number;
- ``namer``: :class:`SceneNamer`, each scene's title and what is happening in it.
"""

from __future__ import annotations

from omnia.plugins.samples.sample.movie_listening.add_film.translating.namer import (
    SceneNamer,
)
from omnia.plugins.samples.sample.movie_listening.add_film.translating.translator import (
    LineTranslator,
)

__all__ = ["LineTranslator", "SceneNamer"]
