"""A film's lines gathered into scenes, one clip and one note each. Pure.

- ``cutter``: :class:`SceneCutter` and :class:`Scene`.
"""

from __future__ import annotations

from omnia.plugins.samples.sample.movie_listening.add_film.scenes.cutter import (
    Scene,
    SceneCutter,
)

__all__ = ["Scene", "SceneCutter"]
