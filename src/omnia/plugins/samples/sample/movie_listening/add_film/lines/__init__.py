"""A film's spoken lines: read from a subtitle, cleaned, paired with Vietnamese, written on a note.

Pure: no ``aqt``/``anki``.

- ``spoken``: :class:`FilmLine`, one line with its times and its words' times.
- ``subtitle_text``: :class:`SubtitleText`, SubRip and WebVTT read into lines.
- ``cleaner``: :class:`LineCleaner`, which leaves only what is said.
- ``pairing``: :class:`TranslationPairing`, two languages' lines matched by time.
- ``note_format``: :class:`NoteLines`, the note's Lines, Words and Check fields.
"""

from __future__ import annotations

from omnia.plugins.samples.sample.movie_listening.add_film.lines.cleaner import (
    LineCleaner,
)
from omnia.plugins.samples.sample.movie_listening.add_film.lines.note_format import (
    NoteLines,
    clock,
)
from omnia.plugins.samples.sample.movie_listening.add_film.lines.pairing import (
    TranslationPairing,
)
from omnia.plugins.samples.sample.movie_listening.add_film.lines.spoken import FilmLine
from omnia.plugins.samples.sample.movie_listening.add_film.lines.subtitle_text import (
    SubtitleText,
)

__all__ = [
    "FilmLine",
    "LineCleaner",
    "NoteLines",
    "SubtitleText",
    "TranslationPairing",
    "clock",
]
