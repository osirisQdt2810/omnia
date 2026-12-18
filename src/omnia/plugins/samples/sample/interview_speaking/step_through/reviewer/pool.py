"""Every note's parts of a note type, for the choices between parts: :class:`PartPool`.

A choice asks part k among the part k of other notes, so the other notes' parts are read once
per review session: off the main thread when the feature starts and after each session (notes
added or edited meanwhile are read again), else on the spot the first time a choice needs them.
Imports Anki only through ``anki_compat``.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from typing import Any, Optional

from omnia.core.components.logs import get_logger
from omnia.core.system import anki_compat
from omnia.plugins.samples.sample.interview_speaking.step_through.answer import (
    AnswerParts,
)
from omnia.plugins.samples.sample.interview_speaking.step_through.asking import (
    PoolNote,
)
from omnia.plugins.samples.sample.interview_speaking.step_through.config import (
    DEFAULT_FORMAT_FIELD,
    DEFAULT_GROUP_FIELD,
)

logger = get_logger("sample_library")

#: Reads ``(note id, {field: value})`` of a note type's notes (``note_type_field_values``).
Read = Callable[..., Sequence[tuple[int, dict[str, str]]]]


class PartPool:
    """The other notes' parts, per note type and the fields its entry reads."""

    def __init__(self, read: Optional[Read] = None) -> None:
        # None: the collection's own, looked up when read (so a test's stand-in is seen).
        self._read = read
        self._notes: dict[tuple[str, str, str], tuple[PoolNote, ...]] = {}

    def notes(self, note_type: str, entry: Any) -> tuple[PoolNote, ...]:
        """``note_type``'s notes with parts: the warm pool, else read now (once)."""
        key = self._key(note_type, entry)
        if key not in self._notes:
            self._notes[key] = self._load(note_type, entry)
        return self._notes[key]

    def warm(self, note_type: str, entry: Any) -> None:
        """Read ``note_type``'s notes off the main thread, ready for its first choice."""
        key = self._key(note_type, entry)

        def store(notes: tuple[PoolNote, ...]) -> None:
            self._notes.setdefault(key, notes)

        def failed(exc: Exception) -> None:
            logger.warning(
                "step_through: could not read the parts of %s: %s", note_type, exc
            )

        anki_compat.run_in_background(
            lambda: self._load(note_type, entry), on_success=store, on_failure=failed
        )

    def forget(self) -> None:
        """The session ended: notes may change before the next one."""
        self._notes.clear()

    @staticmethod
    def _key(note_type: str, entry: Any) -> tuple[str, str, str]:
        return (note_type, str(entry.parts_field), str(entry.answer_field))

    def _load(self, note_type: str, entry: Any) -> tuple[PoolNote, ...]:
        fields = [
            entry.parts_field,
            entry.answer_field,
            DEFAULT_GROUP_FIELD,
            DEFAULT_FORMAT_FIELD,
        ]
        read = self._read or anki_compat.note_type_field_values
        found = []
        for note_id, values in read(note_type, fields):
            parts = AnswerParts.of(
                values.get(entry.parts_field, ""),
                values.get(entry.answer_field, ""),
                answer_format=values.get(DEFAULT_FORMAT_FIELD, ""),
            )
            if parts.stepped:
                texts = tuple(part.text for part in parts.parts)
                group = values.get(DEFAULT_GROUP_FIELD, "").strip()
                found.append(PoolNote(int(note_id), group, texts))
        return tuple(found)
