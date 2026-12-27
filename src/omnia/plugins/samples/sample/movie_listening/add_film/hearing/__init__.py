"""A film heard by a speech model: its sound cut at pauses, each piece transcribed, lines made.

Pure: no ``aqt``/``anki``; the speech provider is handed in (Omnia's own provider layer).

- ``pieces``: :class:`PieceCutter`, the sound cut where it is quiet.
- ``transcriber``: :class:`FilmTranscriber`, the pieces heard and put back in film time.
- ``line_builder``: :class:`LineBuilder`, a run of words cut into lines to read.
"""

from __future__ import annotations

from omnia.plugins.samples.sample.movie_listening.add_film.hearing.line_builder import (
    LineBuilder,
)
from omnia.plugins.samples.sample.movie_listening.add_film.hearing.pieces import (
    Piece,
    PieceCutter,
)
from omnia.plugins.samples.sample.movie_listening.add_film.hearing.transcriber import (
    FilmTranscriber,
    HeardFilm,
)

__all__ = [
    "FilmTranscriber",
    "HeardFilm",
    "LineBuilder",
    "Piece",
    "PieceCutter",
]
