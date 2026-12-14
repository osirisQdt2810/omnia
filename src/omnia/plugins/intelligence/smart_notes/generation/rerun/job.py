"""A long "regenerate these fields" run, as data that survives a restart (:class:`RerunJob`).

Pure: no ``aqt``/``anki`` import.

A Browser batch over thousands of notes runs as one background operation and writes at the
end, so quitting Anki halfway throws the whole run away — and running it again pays for every
note a second time. A job instead names WHAT to remake (one note type, a few fields) and WHICH
notes are still to do; the runner takes them a chunk at a time, writes each chunk, and only
then crosses its notes off. A restart repeats at most the chunk that was in flight.

The fields are remade with their overwrite switch on; every other field keeps its own switch,
so what depends on a remade field follows it exactly as in any run (a ``recompute`` edge
follows; anything else keeps its value).
"""

from __future__ import annotations

from collections.abc import Collection, Sequence
from dataclasses import dataclass, replace
from typing import TYPE_CHECKING, Any, Optional

if TYPE_CHECKING:
    from omnia.plugins.intelligence.smart_notes.config import SmartNotesSettings


@dataclass(frozen=True)
class RerunJob:
    """What a resumable run remakes, and where it has got to.

    Attributes:
        profile: The Anki profile the note ids belong to (ids mean nothing in another one).
        note_type: The note type whose fields are remade.
        fields: The fields to remake, as the note type names them.
        remaining: The notes still to do, in order.
        total: How many notes the job started with.
    """

    profile: str
    note_type: str
    fields: tuple[str, ...]
    remaining: tuple[int, ...]
    total: int

    @classmethod
    def new(
        cls,
        profile: str,
        note_type: str,
        fields: Sequence[str],
        note_ids: Sequence[int],
    ) -> RerunJob:
        """A job over ``note_ids`` (duplicates dropped, order kept)."""
        ids = tuple(dict.fromkeys(int(nid) for nid in note_ids))
        return cls(profile, note_type, tuple(fields), ids, len(ids))

    @property
    def done(self) -> int:
        """How many notes are crossed off."""
        return self.total - len(self.remaining)

    @property
    def finished(self) -> bool:
        """Whether every note is done."""
        return not self.remaining

    def next_chunk(self, size: int) -> list[int]:
        """The next ``size`` notes to run (fewer at the end)."""
        return list(self.remaining[: max(1, size)])

    def without(self, note_ids: Collection[int]) -> RerunJob:
        """The job with ``note_ids`` crossed off."""
        gone = set(note_ids)
        return replace(
            self, remaining=tuple(nid for nid in self.remaining if nid not in gone)
        )

    def settings_for(
        self, settings: SmartNotesSettings
    ) -> Optional[SmartNotesSettings]:
        """``settings`` narrowed to this job: its note type only, its fields set to overwrite.

        ``regenerate_when_batching`` is switched off, or EVERY field would be remade (and paid
        for). ``None`` when the note type has no Smart Notes config any more.
        """
        config = settings.note_type_config(self.note_type)
        if config is None:
            return None
        wanted = {name.strip().lower() for name in self.fields}
        rows = [
            (
                row.copy(update={"overwrite": True})
                if row.field.strip().lower() in wanted
                else row
            )
            for row in config.fields
        ]
        narrowed: SmartNotesSettings = settings.copy(
            update={
                "note_types": [config.copy(update={"fields": rows})],
                "regenerate_when_batching": False,
            }
        )
        return narrowed

    def to_dict(self) -> dict[str, Any]:
        """The job as JSON-ready data."""
        return {
            "profile": self.profile,
            "note_type": self.note_type,
            "fields": list(self.fields),
            "remaining": list(self.remaining),
            "total": self.total,
        }

    @classmethod
    def from_dict(cls, data: Any) -> Optional[RerunJob]:
        """The job ``data`` describes, or ``None`` when it is not one (a damaged file)."""
        try:
            remaining = tuple(int(nid) for nid in data["remaining"])
            return cls(
                profile=str(data["profile"]),
                note_type=str(data["note_type"]),
                fields=tuple(str(name) for name in data["fields"]),
                remaining=remaining,
                total=max(int(data["total"]), len(remaining)),
            )
        except (KeyError, TypeError, ValueError):
            return None
