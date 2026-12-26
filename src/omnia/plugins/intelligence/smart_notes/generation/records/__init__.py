"""What a generation run writes onto notes, and the per-note-type rules it reads.

- ``store``: :class:`SmartNotesStore`, the Smart Notes rules of each note type, in the synced
  collection config;
- ``gen_status``: the status a generation leaves on each field, and who judges it;
- ``provenance``: the mark on content Omnia wrote, so an edit by the learner is told apart;
- ``note_locks``: :class:`NoteLocks` and the writer that saves a generated note under its lock;
- ``replaced_media``: :class:`ReplacedMedia`, the old sounds and pictures a write leaves behind, trashed.
"""

from __future__ import annotations

from omnia.plugins.intelligence.smart_notes.generation.records.store import (
    SmartNotesStore,
)

__all__ = ["SmartNotesStore"]
