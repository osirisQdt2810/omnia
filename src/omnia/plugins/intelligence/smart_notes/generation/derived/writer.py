"""Writing some of a refresh's changes into the collection as ONE undo step (:class:`DerivedWriter`).

Run inside a ``CollectionOp``, so the Browser and the reviewer redraw when it is done, and
Edit → Undo takes them back at once, under the refresh's own name.

The pass read the notes minutes before: a note deleted meanwhile, or a field that no longer
holds what was read (the learner edited it, a batch wrote it), is left alone and counted as
stale rather than overwritten.

``aqt`` is never imported and :mod:`omnia.core.system.anki_compat` imports Anki lazily, so the
write is tested against a fake collection.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from omnia.core.system import anki_compat
from omnia.plugins.intelligence.smart_notes.generation.derived.changes import (
    FieldChange,
)
from omnia.plugins.intelligence.smart_notes.generation.records.replaced_media import (
    ReplacedMedia,
)


class DerivedWriter:
    """Writes planned field changes into their notes.

    Args:
        changes: What the pass found.
        undo_label: The undo step's name, as Edit → Undo shows it.
    """

    def __init__(self, changes: Sequence[FieldChange], undo_label: str) -> None:
        self._changes = tuple(changes)
        self._undo_label = undo_label
        self.written = 0
        self.notes = 0
        self.stale = 0

    def write(self, col: Any) -> Any:
        """Write every change whose field still holds what was read; return the ``OpChanges``.

        Nothing to write opens no undo step.
        """
        notes = []
        replaced: list[str] = []
        self.written = self.stale = 0
        for note_id, changes in self._by_note().items():
            note = anki_compat.get_note_or_none(note_id, col)
            if note is None:
                self.stale += len(changes)
                continue
            touched = False
            for change in changes:
                if change.field in note and str(note[change.field]) == change.before:
                    note[change.field] = change.value
                    replaced += ReplacedMedia.between(change.before, change.value)
                    self.written += 1
                    touched = True
                else:
                    self.stale += 1
                    # A sound made for it is on the disk already, and nothing will name it.
                    now = str(note[change.field]) if change.field in note else ""
                    replaced += ReplacedMedia.between(change.value, now)
            if touched:
                notes.append(note)
        self.notes = len(notes)
        if not notes:
            ReplacedMedia.trash(replaced, col)
            return anki_compat.update_notes([], col)
        position = col.add_custom_undo_entry(self._undo_label)
        col.update_notes(notes)
        changes = col.merge_undo_entries(position)
        # A sample update can voice a sound row again on every note: thousands of old clips.
        ReplacedMedia.trash(replaced, col)
        return changes

    def _by_note(self) -> dict[int, list[FieldChange]]:
        grouped: dict[int, list[FieldChange]] = {}
        for change in self._changes:
            grouped.setdefault(change.note_id, []).append(change)
        return grouped
