"""My films: the films whose scenes are in the collection, one picture each.

- ``collected``: :class:`ShelvedFilm`, and :class:`FilmShelf`, which reads them from the notes.
- ``service``: :class:`ShelfService`, its menu entry, its window, and the pictures.
"""

from __future__ import annotations

from omnia.plugins.samples.sample.movie_listening.add_film.shelf.collected import (
    FilmShelf,
    ShelvedFilm,
)
from omnia.plugins.samples.sample.movie_listening.add_film.shelf.service import (
    ShelfService,
)

__all__ = ["FilmShelf", "ShelfService", "ShelvedFilm"]
