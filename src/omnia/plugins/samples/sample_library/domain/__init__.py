"""What a sample IS, read from ``samples/<id>/`` (pure; no ``aqt``/``anki``).

* :mod:`.catalog` — reading and validating ``samples/<id>/`` into :class:`Sample`;
* :mod:`.document` — ``sample.md``, one sample as one readable document;
* :mod:`.note_type` — a note type's shape (fields, templates, CSS, sort field);
* :mod:`.smart_notes_entry` — merging the Smart Notes rules into ``omnia:smart_notes`` as raw
  JSON.
"""

from __future__ import annotations

from omnia.plugins.samples.sample_library.domain.catalog import (
    ManifestError,
    Sample,
    SampleCatalog,
    SampleManifest,
    WordMasteryRoles,
)
from omnia.plugins.samples.sample_library.domain.document import (
    DOCUMENT_FILE,
    SampleDocument,
    SampleDocumentError,
)
from omnia.plugins.samples.sample_library.domain.note_type import (
    NoteTypeDiff,
    NoteTypeNames,
    NoteTypeSpec,
    NoteTypeSpecError,
)
from omnia.plugins.samples.sample_library.domain.smart_notes_entry import (
    SMART_NOTES_CONFIG_KEY,
    SmartNotesEntryMerge,
)

__all__ = [
    "DOCUMENT_FILE",
    "SMART_NOTES_CONFIG_KEY",
    "ManifestError",
    "NoteTypeDiff",
    "NoteTypeNames",
    "NoteTypeSpec",
    "NoteTypeSpecError",
    "Sample",
    "SampleCatalog",
    "SampleDocument",
    "SampleDocumentError",
    "SampleManifest",
    "SmartNotesEntryMerge",
    "WordMasteryRoles",
]
