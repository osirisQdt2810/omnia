"""A long "generate these fields" run, as data that survives a restart (:class:`GenerateJob`).

Pure: no ``aqt``/``anki`` import.

A Browser batch over thousands of notes would be one background operation written at the end,
so quitting Anki halfway would throw the whole run away — and running it again pays for every
note a second time. A job instead names WHAT to make (the note types, the fields picked, whether
filled fields are overwritten) and WHICH notes are still to do; the runner takes them a chunk at
a time, writes each chunk, and only then crosses its notes off. A restart repeats at most the
chunk that was in flight.

How a job narrows the settings (:meth:`GenerateJob.settings_for`):

* **no overwrite** — every picked field is made only where it is empty; a filled field is
  remade only when it follows (``recompute``) a field this run filled, exactly as in any run;
* **overwrite** — every picked field is made again, under the overwrite scope chosen (what
  Omnia generated only, what it did not, or anything);
* a field that was not picked is not made at all — unless it follows (``recompute``) a picked
  field, or one of those followers: then it is kept in step, remade when its source changes and
  made where empty, so a picked list never leaves its picked word and audio behind.

Jobs saved before the Browser had one action (the old "Regenerate fields…") carry neither the
overwrite choice nor ``only_picked``: they are read as what they were — overwrite the picked
fields under the settings' scope, and leave every other field on its own Overwrite switch — so
a run a restart interrupted goes on exactly as it started.

The module's second section is :class:`JobSlice`, one chunk's progress shown as the whole job's.
"""

from __future__ import annotations

from collections.abc import Collection, Sequence
from dataclasses import dataclass, replace
from typing import TYPE_CHECKING, Any, Optional

from omnia.core.system.concurrency.progress import JobTracker
from omnia.plugins.intelligence.smart_notes.generation.progress import ProgressSurface

if TYPE_CHECKING:
    from omnia.plugins.intelligence.smart_notes.config import SmartNotesSettings


# --- The job ----------------------------------------------------------------------------------

#: The overwrite choice that fills empty fields only.
NO_OVERWRITE = "none"
#: The overwrite choice of a job saved by the old "Regenerate fields…": overwrite, under the
#: scope the settings name when each chunk runs. Never offered; only read back.
SETTINGS_SCOPE = ""


def default_overwrite(settings: SmartNotesSettings) -> str:
    """The overwrite choice a run starts on: the settings' own (Regenerate when batching, and
    then its "When overwriting, replace" scope)."""
    if not settings.regenerate_when_batching:
        return NO_OVERWRITE
    return str(settings.overwrite_scope)


@dataclass(frozen=True)
class GenerateJob:
    """What a resumable run makes, and where it has got to.

    Attributes:
        profile: The Anki profile the note ids belong to (ids mean nothing in another one).
        note_types: The note types whose fields are made.
        fields: The fields picked, as the note types name them.
        remaining: The notes still to do, in order.
        total: How many notes the job started with.
        overwrite: :data:`NO_OVERWRITE`, an overwrite scope
            (:data:`~omnia.plugins.intelligence.smart_notes.generation.records.provenance.SCOPES`),
            or :data:`SETTINGS_SCOPE` (an old job only).
        only_picked: Whether the fields not picked are left alone (an old job: they kept their
            own Overwrite switch).
        failed: The notes done that failed (for the counts shown, and a retry).
        skipped: How many notes done had nothing to make (out of their deck scope, or every
            field already filled): neither generated nor failed.
    """

    profile: str
    note_types: tuple[str, ...]
    fields: tuple[str, ...]
    remaining: tuple[int, ...]
    total: int
    overwrite: str = NO_OVERWRITE
    only_picked: bool = True
    failed: tuple[int, ...] = ()
    skipped: int = 0

    @classmethod
    def new(
        cls,
        profile: str,
        note_types: Sequence[str],
        fields: Sequence[str],
        note_ids: Sequence[int],
        overwrite: str = NO_OVERWRITE,
    ) -> GenerateJob:
        """A job over ``note_ids`` (duplicates dropped, order kept)."""
        ids = tuple(dict.fromkeys(int(nid) for nid in note_ids))
        return cls(
            profile, tuple(note_types), tuple(fields), ids, len(ids), str(overwrite)
        )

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

    def without(
        self, note_ids: Collection[int], failed: Collection[int] = (), skipped: int = 0
    ) -> GenerateJob:
        """The job with ``note_ids`` crossed off, those of them in ``failed`` as failures and
        ``skipped`` of them as having had nothing to make."""
        gone = set(note_ids)
        newly = [nid for nid in dict.fromkeys(failed) if nid in gone]
        return replace(
            self,
            remaining=tuple(nid for nid in self.remaining if nid not in gone),
            failed=self.failed + tuple(nid for nid in newly if nid not in self.failed),
            skipped=self.skipped + max(0, int(skipped)),
        )

    def with_failed(self, note_ids: Collection[int]) -> GenerateJob:
        """The job with ``note_ids`` counted as failed (not crossed off: a stopped chunk)."""
        added = tuple(nid for nid in dict.fromkeys(note_ids) if nid not in self.failed)
        return replace(self, failed=self.failed + added) if added else self

    def settings_for(
        self, settings: SmartNotesSettings
    ) -> Optional[SmartNotesSettings]:
        """``settings`` narrowed to this job: its note types only, its fields as it says.

        ``regenerate_when_batching`` is switched off, or EVERY field would be overwritten (and
        paid for). ``None`` when none of its note types has a Smart Notes config any more.
        """
        overwrite = self.overwrite != NO_OVERWRITE
        wanted = {name.strip().lower() for name in self.fields}
        configs = []
        for note_type in self.note_types:
            config = settings.note_type_config(note_type)
            if config is None:
                continue
            following = _followers(config.fields, wanted)
            rows = []
            for row in config.fields:
                name = row.field.strip().lower()
                if name in wanted:
                    rows.append(row.copy(update={"overwrite": overwrite}))
                elif not self.only_picked:
                    rows.append(row)
                elif name in following:
                    # Follow-only: never overwritten for itself, remade when its source is.
                    rows.append(row.copy(update={"overwrite": False}))
                else:
                    rows.append(row.copy(update={"enabled": False}))
            configs.append(config.copy(update={"fields": rows}))
        if not configs:
            return None
        scope = (
            self.overwrite
            if overwrite and self.overwrite != SETTINGS_SCOPE
            else settings.overwrite_scope
        )
        narrowed: SmartNotesSettings = settings.copy(
            update={
                "note_types": configs,
                "regenerate_when_batching": False,
                "overwrite_scope": scope,
            }
        )
        return narrowed

    def to_dict(self) -> dict[str, Any]:
        """The job as JSON-ready data."""
        return {
            "profile": self.profile,
            "note_types": list(self.note_types),
            "fields": list(self.fields),
            "remaining": list(self.remaining),
            "total": self.total,
            "overwrite": self.overwrite,
            "only_picked": self.only_picked,
            "failed": list(self.failed),
            "skipped": self.skipped,
        }

    @classmethod
    def from_dict(cls, data: Any) -> Optional[GenerateJob]:
        """The job ``data`` describes, or ``None`` when it is not one (a damaged file).

        A job the old "Regenerate fields…" saved (one ``note_type``, no ``overwrite``) is read
        as what it was; see the module docstring.
        """
        try:
            remaining = tuple(int(nid) for nid in data["remaining"])
            if "note_types" in data:
                note_types = tuple(str(name) for name in data["note_types"])
            else:
                note_types = (str(data["note_type"]),)
            return cls(
                profile=str(data["profile"]),
                note_types=note_types,
                fields=tuple(str(name) for name in data["fields"]),
                remaining=remaining,
                total=max(int(data["total"]), len(remaining)),
                overwrite=str(data.get("overwrite", SETTINGS_SCOPE)),
                only_picked=bool(data.get("only_picked", False)),
                failed=tuple(int(nid) for nid in data.get("failed", ())),
                skipped=max(0, int(data.get("skipped", 0))),
            )
        except (KeyError, TypeError, ValueError, AttributeError):
            return None


def _followers(rows: Sequence[Any], picked: Collection[str]) -> set[str]:
    """The lower-cased fields that follow (``recompute``) a picked field, directly or through
    another follower."""
    kept = set(picked)
    following: set[str] = set()
    grew = True
    while grew:
        grew = False
        for row in rows:
            name = row.field.strip().lower()
            if name in kept:
                continue
            sources = {
                dep.field.strip().lower()
                for dep in getattr(row, "depends_on", ())
                if dep.recompute
            }
            if sources & kept:
                kept.add(name)
                following.add(name)
                grew = True
    return following


# --- One chunk's progress ---------------------------------------------------------------------
# One chunk's progress, reported as part of the whole job (:class:`JobSlice`).
#
# The runner hands each chunk to the ordinary batch, which reports "12 of 50". The learner is
# watching the job — "1,212 of 4,200" — so this surface shifts every count by the notes already
# done and leaves starting and finishing the bar to the runner, which owns the whole job.


class JobSlice(ProgressSurface):
    """A chunk's progress written into the job's tracker.

    Args:
        tracker: The job's tracker (started and finished by the runner).
        offset: How many notes of the job were done before this chunk.
    """

    def __init__(self, tracker: JobTracker, offset: int) -> None:
        self._tracker = tracker
        self._offset = offset

    def publish(self, done: int, total: int) -> None:
        self._tracker.record(self._offset + done)

    def hold(self, reason: str) -> None:
        self._tracker.hold(reason)

    def cancelled(self) -> bool:
        return self._tracker.cancelled
