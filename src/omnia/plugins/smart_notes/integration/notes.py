"""Small per-note helpers shared by Smart Notes' background writers.

Three writers can touch the note a reviewer is looking at — the clipper regeneration
(:mod:`.regen`), review-time pre-generation (:mod:`.review`) and the review-edit refresh
(:mod:`.review_edit`). They read a note the same way, and the last two must not generate the
same note at once, so the reading and the per-note lock live here once.
"""

from __future__ import annotations

from typing import Any


def note_type_name(note: Any) -> str:
    """Return the note's note-type name across Anki versions (``note_type`` / ``model``)."""
    for attr in ("note_type", "model"):
        getter = getattr(note, attr, None)
        if callable(getter):
            data = getter()
            if isinstance(data, dict):
                return str(data.get("name", ""))
    return ""


def note_fields(note: Any) -> dict[str, str]:
    """The note's fields as a plain ``{name: value}`` dict, copied off the live note.

    A copy, so a later write to the note cannot change what was read — the snapshot a diff or a
    background generation works from must stay the value it was when it was taken.
    """
    return {name: str(note[name]) for name in note.keys()}  # noqa: SIM118


class NoteLocks:
    """Note ids being generated right now, shared by the review-time writers.

    Review pre-generation and the review-edit refresh both write the note on screen in the
    background. Two runs on one note would each re-read it, generate, and write — and the later
    write silently discards the earlier one. One lock per note id, held for the length of a run,
    makes the second writer wait (or skip) instead. Main thread only, like every caller.
    """

    def __init__(self) -> None:
        """Start with no note held."""
        self._held: set[int] = set()

    def try_acquire(self, note_id: int) -> bool:
        """Hold ``note_id`` and return True, or return False when it is already held."""
        if note_id in self._held:
            return False
        self._held.add(note_id)
        return True

    def release(self, note_id: int) -> None:
        """Let go of ``note_id`` (safe when it is not held)."""
        self._held.discard(note_id)

    def __contains__(self, note_id: object) -> bool:
        """Whether ``note_id`` is held right now."""
        return note_id in self._held
