"""The films in the collection (:class:`FilmShelf`), read from the notes of their scenes."""

from __future__ import annotations

import html
import re
from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Any, ClassVar

from omnia.core.language.notes.tables import FieldRows
from omnia.core.system import anki_compat
from omnia.plugins.samples.sample.movie_listening.scene.fields import NoteLines


@dataclass(frozen=True)
class ShelvedFilm:
    """One film whose scenes are in the collection.

    Attributes:
        name: Its name, as its notes have it.
        deck: The deck most of its cards are in.
        scenes: How many scenes it has.
        seconds: How long they are together.
        studied: How many of them were answered at least once.
        cover: The clip its picture is taken from: a file of the media folder, ``""`` for none.
        talk: Whether it is a podcast: a sound, with no picture.
    """

    name: str
    deck: str
    scenes: int
    seconds: float
    studied: int
    cover: str
    talk: bool


@dataclass
class _Gathered:
    """What the notes of one film come to so far."""

    decks: Counter[int] = field(default_factory=Counter)
    clips: list[str] = field(default_factory=list)
    scenes: int = 0
    seconds: float = 0.0
    studied: int = 0
    newest: int = 0


class FilmShelf:
    """Reads the films of some note types.

    Args:
        note_types: Their names.
    """

    _CLIP: ClassVar[re.Pattern[str]] = re.compile(
        r"""<(?:video|audio)[^>]*?\bsrc=["']([^"']+)["']""", re.IGNORECASE
    )

    def __init__(self, note_types: Sequence[str]) -> None:
        self._note_types = tuple(note_types)

    def read(self, col: Any = None) -> list[ShelvedFilm]:
        """The films, the one added last first."""
        films: dict[str, _Gathered] = {}
        for name in self._note_types:
            query = f'"note:{anki_compat.escape_search_term(name)}"'
            for note_id in anki_compat.find_note_ids(query, col):
                note = anki_compat.get_note_or_none(note_id, col)
                if note is not None:
                    self._gather(films, note)
        newest_first = sorted(films.items(), key=lambda f: f[1].newest, reverse=True)
        return [self._film(name, found, col) for name, found in newest_first]

    def _gather(self, films: dict[str, _Gathered], note: Any) -> None:
        fields = dict(note.items())
        name = " ".join(FieldRows.read(fields.get("Film", "")))
        cards = note.cards()
        if not name or not cards:
            return
        film = films.setdefault(name, _Gathered())
        film.scenes += 1
        film.newest = max(film.newest, int(note.id))
        film.studied += any(int(card.reps) > 0 for card in cards)
        film.decks.update(
            deck
            for deck in map(anki_compat.effective_deck_id, cards)
            if deck is not None
        )
        film.clips += self._CLIP.findall(fields.get("Clip", ""))[:1]
        lines = NoteLines.read(fields.get("Lines", ""))
        film.seconds += max((line.end for line in lines), default=0.0)

    @classmethod
    def _film(cls, name: str, found: _Gathered, col: Any) -> ShelvedFilm:
        pictures = [clip for clip in found.clips if not clip.endswith(".mp3")]
        # A third of the way in: past the titles, and before anything is given away.
        cover = (pictures or found.clips or [""])[
            len(pictures or found.clips) // 3 if found.clips else 0
        ]
        deck = found.decks.most_common(1)
        return ShelvedFilm(
            name=name,
            deck=anki_compat.deck_name(deck[0][0], col) if deck else "",
            scenes=found.scenes,
            seconds=found.seconds,
            studied=found.studied,
            cover=html.unescape(cover),
            talk=bool(found.clips) and not pictures,
        )
