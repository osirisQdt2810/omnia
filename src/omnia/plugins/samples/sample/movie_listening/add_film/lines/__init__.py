"""A film's spoken lines: read from a subtitle, cleaned, paired with Vietnamese, gathered into
scenes.

Pure: no ``aqt``/``anki``.

- ``subtitle_text``: :class:`SubtitleText`, SubRip and WebVTT read into lines.
- ``cleaner``: :class:`LineCleaner`, which leaves only what is said.
- ``pairing``: :class:`TranslationPairing`, two languages' lines matched by time.
- ``cutter``: :class:`SceneCutter` and :class:`Scene`, the lines of one clip and one note.
"""

from __future__ import annotations

from omnia.plugins.samples.sample.movie_listening.add_film.lines.cleaner import (
    LineCleaner,
)
from omnia.plugins.samples.sample.movie_listening.add_film.lines.cutter import (
    Scene,
    SceneCutter,
)
from omnia.plugins.samples.sample.movie_listening.add_film.lines.pairing import (
    TranslationPairing,
)
from omnia.plugins.samples.sample.movie_listening.add_film.lines.subtitle_text import (
    SubtitleText,
)

__all__ = [
    "LineCleaner",
    "Scene",
    "SceneCutter",
    "SubtitleText",
    "TranslationPairing",
]
