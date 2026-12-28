"""Writing a run's fixes into the collection as ONE undo step (:class:`FixWriter`).

Run inside a ``CollectionOp``, so the Browser, the editor and the reviewer refresh when it is
done, and Edit → Undo takes the whole run back at once, under its own name.

The run checked a snapshot, and minutes may have passed: a note deleted meanwhile, or whose source
or dest field no longer holds what was checked (the learner edited it, another add-on did), is
left alone and counted as stale. Writing the planned value there would silently replace an edit
the learner made after pressing "Fix phrases…".

``aqt`` is never imported and :mod:`omnia.core.system.anki_compat` imports Anki lazily, so the
write is tested against a fake collection.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from omnia.core.system import anki_compat
from omnia.plugins.intelligence.phrase_check.batch.run import PlannedFix
from omnia.plugins.intelligence.phrase_check.fixing.policy import field_key


class FixWriter:
    """Writes planned fixes into their notes.

    Args:
        fixes: What the run decided.
        undo_label: The undo step's name, as Edit → Undo shows it.
    """

    def __init__(self, fixes: Sequence[PlannedFix], undo_label: str) -> None:
        self._fixes = tuple(fixes)
        self._undo_label = undo_label
        self.written = 0
        self.stale = 0

    def write(self, col: Any) -> Any:
        """Write every fix whose note still holds what was checked; return the ``OpChanges``.

        Nothing to write opens no undo step: an empty step at the top of Undo would point the
        learner at nothing.
        """
        notes = []
        self.written = self.stale = 0
        for note_id, fixes in self._by_note().items():
            note = anki_compat.get_note_or_none(note_id, col)
            if note is None:
                self.stale += len(fixes)
                continue
            touched = False
            for fix in fixes:
                if self._apply(note, fix):
                    self.written += 1
                    touched = True
                else:
                    self.stale += 1
            if touched:
                notes.append(note)
        if not notes:
            return anki_compat.update_notes([], col)
        position = col.add_custom_undo_entry(self._undo_label)
        col.update_notes(notes)
        return anki_compat.merge_into_step(col, position)

    def _by_note(self) -> dict[int, list[PlannedFix]]:
        grouped: dict[int, list[PlannedFix]] = {}
        for fix in self._fixes:
            grouped.setdefault(fix.note_id, []).append(fix)
        return grouped

    @staticmethod
    def _apply(note: Any, fix: PlannedFix) -> bool:
        """Write ``fix`` into ``note`` when both its fields still hold what was checked."""
        fields = {name: str(value) for name, value in note.items()}
        source = field_key(fields, fix.rule.source_field)
        dest = field_key(fields, fix.rule.dest_field)
        if source is None or dest is None:
            return False
        if fields[source] != fix.source or fields[dest] != fix.before:
            return False
        note[dest] = fix.after
        return True
