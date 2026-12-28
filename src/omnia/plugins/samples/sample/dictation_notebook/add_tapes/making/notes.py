"""The old notes found and the new ones written (:class:`TapeNotes`).

The old notes are only read: nothing in them, their cards or their reviews changes. Writing is the
one step that changes the collection, as one undo step.
"""

from __future__ import annotations

import html
import re
from collections.abc import Sequence
from typing import Any

from omnia.core.language.i18n import Text, tr
from omnia.core.system import anki_compat
from omnia.plugins.samples.sample.dictation_notebook.add_tapes.making.draft import (
    TapeDraft,
)
from omnia.plugins.samples.sample.dictation_notebook.add_tapes.reading import (
    OldNoteReader,
    OldTape,
)

#: The deck new tapes go under, unless the settings name another.
PARENT_DECK = "Dictation Notebook"
#: The fields a note type needs to hold a tape.
FIELDS = ("ID", "Title", "Tape", "Photo", "Audio", "Lines", "Answer", "Source")
#: What Anki's Undo calls it.
UNDO = Text("Add tapes", "Thêm băng")


class TapeNotes:
    """Finds and writes tapes.

    Args:
        note_type: The note type of the new notes.
        parent: The deck they go under (``""``: :data:`PARENT_DECK`).
    """

    def __init__(self, note_type: str, parent: str = "") -> None:
        self._note_type = note_type
        self._parent = parent.strip() or PARENT_DECK
        #: How many notes the last :meth:`write` added.
        self.added = 0

    # --- the old notes -----------------------------------------------------------------------
    def old(self, deck: str, col: Any = None) -> list[OldTape]:
        """What the notes under ``deck`` hold of a tape, in the order of their names; the new
        note type's own are no old notes."""
        reader = OldNoteReader()
        own = f'-"note:{anki_compat.escape_search_term(self._note_type)}"'
        query = f'"deck:{anki_compat.escape_search_term(deck)}" {own}'
        found: list[OldTape] = []
        for note_id in anki_compat.find_note_ids(query, col):
            note = anki_compat.get_note_or_none(note_id, col)
            tape = reader.read(int(note_id), dict(note.items())) if note else None
            if tape is not None:
                found.append(tape)
        return sorted(found, key=lambda tape: tape.slug)

    def made(self, col: Any = None) -> set[str]:
        """The IDs of the tapes in the collection."""
        query = f'"note:{anki_compat.escape_search_term(self._note_type)}"'
        notes = (
            anki_compat.get_note_or_none(note_id, col)
            for note_id in anki_compat.find_note_ids(query, col)
        )
        return {note["ID"] for note in notes if note is not None}

    # --- the new ones ------------------------------------------------------------------------
    def deck(self, old_deck: str) -> str:
        """The deck the tapes from ``old_deck`` go to: one of the same last name."""
        return f"{self._parent}::{old_deck.split('::')[-1].strip()}"

    @staticmethod
    def tag(old_deck: str) -> str:
        """The tag the tapes from ``old_deck`` get."""
        last = old_deck.split("::")[-1].lower()
        return "dictation::" + (re.sub(r"[^\w-]+", "-", last).strip("-") or "tapes")

    def write(self, col: Any, old_deck: str, tapes: Sequence[TapeDraft]) -> Any:
        """Add ``tapes``; return Anki's changes. One whose ID is there already is left alone."""
        step = col.add_custom_undo_entry(tr(UNDO))
        model = col.models.by_name(self._note_type)
        deck_id = col.decks.id(self.deck(old_deck), create=True)
        known, notes = self.made(col), []
        for tape in tapes:
            values = self.fields(tape)
            if tape.problem is not None or values["ID"] in known:
                continue
            note = col.new_note(model)
            for name, value in values.items():
                note[name] = value
            note.tags = [self.tag(old_deck)]
            notes.append(note)
            known.add(values["ID"])
        anki_compat.add_notes(col, notes, deck_id)
        self.added = len(notes)
        return anki_compat.merge_into_step(col, step)

    @staticmethod
    def fields(tape: TapeDraft) -> dict[str, str]:
        """The new note's fields. Sound and picture are the old note's own files."""
        old = tape.old
        sound, photo = html.escape(old.sound), html.escape(old.photo)
        return {
            "ID": old.slug,
            "Title": html.escape(tape.title, quote=False),
            "Tape": html.escape(old.label, quote=False),
            "Photo": f'<img src="{photo}">' if photo else "",
            # An element Anki counts as a reference to the file and never queues by itself.
            "Audio": f'<audio src="{sound}" preload="metadata"></audio>',
            "Lines": tape.lines_field,
            "Answer": old.answer,
            "Source": html.escape(old.name, quote=False),
        }
