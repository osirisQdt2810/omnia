"""``get_note``: one of the learner's notes in full — its fields, its tags, each card's schedule.

By the id ``search_notes`` gave (the ``Note 123`` line :class:`~.note_text.NoteText` writes at
the top of each note's passage). The fields are cut longer
than a search shows them; each card's line gives its state, when it is due, its interval, FSRS
stability and recall, ease, reviews and lapses (ADR-070). Only offered while the learner lets the
Assistant read their cards.

Pure: no ``aqt``/``anki``; the reads go through the question's ``CollectionContext``.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any, ClassVar

from omnia.core.intelligence.assistant.agent import ToolResult
from omnia.core.intelligence.assistant.answering.prompting.source_ledger import (
    SourceLedger,
)
from omnia.core.intelligence.assistant.collection.context import CollectionContext
from omnia.core.intelligence.assistant.tools.collection.note_text import NoteText
from omnia.core.intelligence.assistant.tools.contract import AssistantTool
from omnia.core.language.i18n import Text


class GetNoteTool(AssistantTool):
    """Reads one note (see the module docstring).

    Args:
        ledger: The question's sources.
        collection: The question's reads of the collection.
    """

    name = "get_note"
    description = (
        "Read one of the learner's notes in full: its fields, tags, and each card's "
        "schedule (state, due, interval, stability, recall, ease, lapses, suspended). Give "
        "the note id that search_notes returned."
    )
    parameters: ClassVar[Mapping[str, Any]] = {
        "type": "object",
        "properties": {
            "note_id": {"type": "integer", "description": "The note's id."},
        },
        "required": ["note_id"],
    }
    progress = Text("Reading note {note_id}…", "Đang đọc note {note_id}…")

    def __init__(self, ledger: SourceLedger, collection: CollectionContext) -> None:
        super().__init__(ledger)
        self._collection = collection
        self._writer = NoteText(field_chars=400, max_fields=10, budget=1800)

    def run(self, arguments: Mapping[str, Any]) -> ToolResult:
        """The note, or why there is none."""
        note_id = int(arguments["note_id"])
        details = self._collection.read(lambda view: view.note_details([note_id]))
        passage = self._writer.passage(details[0]) if details else None
        if passage is None:
            return ToolResult.failure(
                f"there is no note {note_id}; search_notes gives the ids"
            )
        return self.cite([passage], cut=1800)
