"""A draft's scenes written as one deck (:class:`FilmNotes`): the only step that changes the
collection, as one undo step."""

from __future__ import annotations

import html
import re
from collections import Counter
from collections.abc import Sequence
from pathlib import Path
from typing import Any, Optional

from omnia.core.language.i18n import Text, tr
from omnia.core.language.notes.tables import clock
from omnia.core.system import anki_compat
from omnia.plugins.samples.sample.movie_listening.add_film.making.draft import (
    DraftScene,
    FilmDraft,
)
from omnia.plugins.samples.sample.movie_listening.add_film.making.request import (
    slug_of,
)
from omnia.plugins.samples.sample.movie_listening.scene.fields import NoteLines
from omnia.plugins.samples.sample.movie_listening.scene.writing import SpokenIpa

#: The deck every film's deck is under, unless the settings name another.
PARENT_DECK = "Movie Listening"
#: The fields a note type needs to hold a scene.
FIELDS = (
    "ID",
    "Film",
    "Scene",
    "Starts at",
    "Clip",
    "Lines",
    "Words",
    "Check",
    "Source",
)
#: What Anki's Undo calls it.
UNDO = Text("Add a film", "Thêm phim")


def deck_of(name: str, parent: str = "") -> str:
    """The deck a new film ``name`` gets under ``parent`` (``""``: :data:`PARENT_DECK`).

    ``parent`` may be nested; the film's own colons would make decks of their own.
    """
    film = " - ".join(p.strip() for p in name.split("::") if p.strip())
    return f"{parent.strip() or PARENT_DECK}::{film}"


class FilmNotes:
    """Writes scenes as notes of ``note_type``, a new film's in a deck under ``parent``."""

    def __init__(self, note_type: str, parent: str = "") -> None:
        self._note_type = note_type
        self._parent = parent
        #: How many notes the last :meth:`write` added.
        self.added = 0

    def known(self, slug: str, col: Any = None) -> set[str]:
        """The IDs of the film's scenes already in the collection."""
        return {note["ID"] for note in self._notes(slug, col)}

    def deck(self, name: str, col: Any = None) -> str:
        """The deck the scenes of the film ``name`` go to: the one its scenes are in now,
        wherever the learner moved it, or a new one."""
        home = self._home(slug_of(name), col)
        if home is None:
            return deck_of(name, self._parent)
        return anki_compat.deck_name(home, col)

    def _notes(self, slug: str, col: Any) -> list[Any]:
        """The film's notes in the collection."""
        query = (
            f'"note:{anki_compat.escape_search_term(self._note_type)}" "ID:{slug}-*"'
        )
        # The search also finds a film whose name goes on from this one's: Alien, Alien Two.
        own = re.compile(rf"{re.escape(slug)}-\d+")
        found = (
            anki_compat.get_note_or_none(note_id, col)
            for note_id in anki_compat.find_note_ids(query, col)
        )
        return [n for n in found if n is not None and own.fullmatch(n["ID"])]

    def _home(self, slug: str, col: Any) -> Optional[int]:
        """The deck most of the film's cards belong to, or None: it has none yet."""
        decks = Counter(
            anki_compat.effective_deck_id(card)
            for note in self._notes(slug, col)
            for card in note.cards()
        )
        return decks.most_common(1)[0][0] if decks else None

    def write(self, col: Any, draft: FilmDraft, scenes: Sequence[DraftScene]) -> Any:
        """Add ``scenes`` to the film's deck (:meth:`deck`); return Anki's changes.

        A scene whose ID is there already is left as the learner has it.
        """
        step = col.add_custom_undo_entry(tr(UNDO))
        model = col.models.by_name(self._note_type)
        deck_id = col.decks.id(self.deck(draft.request.name, col), create=True)
        known = self.known(draft.request.slug, col)
        notes: list[Any] = []
        for made in scenes:
            values = self.fields(draft, made)
            if values["ID"] in known:
                continue
            clip = str(col.media.add_file(str(made.clip)))
            values["Clip"] = self.clip_html(clip, talk=draft.request.talk)
            note = col.new_note(model)
            for name, value in values.items():
                # A note type of an older version has no field for the questions yet.
                if name in FIELDS or name in note:
                    note[name] = value
            notes.append(note)
        anki_compat.add_notes(col, notes, deck_id)
        self.added = len(notes)
        return anki_compat.merge_into_step(col, step)

    @staticmethod
    def fields(draft: FilmDraft, made: DraftScene) -> dict[str, str]:
        """The note's fields but its clip."""
        scene = made.scene
        written = NoteLines.of_scene(
            scene.lines,
            scene.start,
            {line: tr(what) for line, what in made.report.by_line().items()},
        )
        return {
            # By its time in the film, not its number: adding another part of the film, or
            # the same one again, finds the scenes that are there.
            "ID": f"{draft.request.slug}-{int(scene.start):05d}",
            "Film": html.escape(draft.request.name, quote=False),
            # "3 / 24 | On the bridge | Two friends say goodbye.": the card reads its parts.
            "Scene": " | ".join(
                part
                for part in (
                    f"{made.number} / {len(draft.scenes)}",
                    html.escape(scene.title, quote=False),
                    html.escape(scene.about, quote=False) if scene.title else "",
                )
                if part
            ),
            "Starts at": clock(scene.start, tenths=False),
            "Lines": written.lines_field,
            "Words": written.words_field,
            "Check": written.check_field,
            "Source": html.escape(draft.source, quote=False),
            "IPA": SpokenIpa().field(written.lines),
            "Quiz": made.asked.quiz_field,
            "Talk": made.asked.talk.field,
        }

    @staticmethod
    def clip_html(name: str, *, talk: bool = False) -> str:
        """The Clip field: an element Anki counts as a reference to the file and never queues.
        A podcast's says so (``data-kind``, a template contract): its card draws a wave, and
        speaks of parts."""
        source = html.escape(name, quote=True)
        if Path(name).suffix == ".mp3":
            kind = ' data-kind="podcast"' if talk else ""
            return f'<audio src="{source}" preload="metadata"{kind}></audio>'
        return f'<video src="{source}" preload="metadata" playsinline=""></video>'
