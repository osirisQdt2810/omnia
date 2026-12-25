"""A draft's scenes written as one deck (:class:`FilmNotes`): the only step that changes the
collection, as one undo step."""

from __future__ import annotations

import html
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from omnia.core.language.i18n import Text, tr
from omnia.core.system import anki_compat
from omnia.plugins.samples.sample.movie_listening.add_film.lines import (
    NoteLines,
    clock,
)
from omnia.plugins.samples.sample.movie_listening.add_film.making.draft import (
    DraftScene,
    FilmDraft,
)

#: The deck every film's deck is under.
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


def deck_of(name: str) -> str:
    """The deck of the film ``name``: its own colons would make decks of their own."""
    return (
        f"{PARENT_DECK}::{' - '.join(p.strip() for p in name.split('::') if p.strip())}"
    )


class FilmNotes:
    """Writes scenes as notes of ``note_type``."""

    def __init__(self, note_type: str) -> None:
        self._note_type = note_type
        #: How many notes the last :meth:`write` added.
        self.added = 0

    def known(self, slug: str, col: Any = None) -> set[str]:
        """The IDs of the film's scenes already in the collection."""
        query = (
            f'"note:{anki_compat.escape_search_term(self._note_type)}" "ID:{slug}-*"'
        )
        found = set()
        for note_id in anki_compat.find_note_ids(query, col):
            note = anki_compat.get_note_or_none(note_id, col)
            if note is not None:
                found.add(note["ID"])
        return found

    def write(self, col: Any, draft: FilmDraft, scenes: Sequence[DraftScene]) -> Any:
        """Add ``scenes`` to the film's deck (made when missing); return Anki's changes.

        A scene whose ID is there already is left as the learner has it.
        """
        step = col.add_custom_undo_entry(tr(UNDO))
        model = col.models.by_name(self._note_type)
        deck_id = col.decks.id(deck_of(draft.request.name), create=True)
        known = self.known(draft.request.slug, col)
        self.added = 0
        for made in scenes:
            values = self.fields(draft, made)
            if values["ID"] in known:
                continue
            clip = str(col.media.add_file(str(made.clip)))
            values["Clip"] = self.clip_html(clip)
            note = col.new_note(model)
            for name, value in values.items():
                note[name] = value
            col.add_note(note, deck_id)
            self.added += 1
        return col.merge_undo_entries(step)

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
            "Scene": f"{made.number} / {len(draft.scenes)}",
            "Starts at": clock(scene.start, tenths=False),
            "Lines": written.lines_field,
            "Words": written.words_field,
            "Check": written.check_field,
            "Source": html.escape(draft.source, quote=False),
        }

    @staticmethod
    def clip_html(name: str) -> str:
        """The Clip field: an element Anki counts as a reference to the file and never queues."""
        source = html.escape(name, quote=True)
        if Path(name).suffix == ".mp3":
            return f'<audio src="{source}" preload="metadata"></audio>'
        return f'<video src="{source}" preload="metadata" playsinline=""></video>'
