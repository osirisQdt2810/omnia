"""The agent's tools that read the learner's collection: decks, templates, notes (ADR-070).

All read-only, all through the question's ``CollectionContext`` (on Anki's collection thread).
The deck and template tools are offered while the learner shares their collection; the note
tools only while they also let the Assistant read their cards.

Modules:

- ``list_decks``: :class:`ListDecksTool`, every deck and today's counts.
- ``deck_stats``: :class:`DeckStatsTool`, one deck's cards by state, retention and preset.
- ``get_templates``: :class:`GetTemplatesTool`, a note type's card templates and styling.
- ``search_notes``: :class:`SearchNotesTool`, the notes an Anki search finds.
- ``get_note``: :class:`GetNoteTool`, one note in full, with each card's schedule.
- ``note_text``: :class:`NoteText`, a note written as a cited passage.

Pure: no ``aqt``/``anki`` at import.
"""

from __future__ import annotations

from omnia.core.intelligence.assistant.tools.collection.deck_stats import DeckStatsTool
from omnia.core.intelligence.assistant.tools.collection.get_note import GetNoteTool
from omnia.core.intelligence.assistant.tools.collection.get_templates import (
    GetTemplatesTool,
)
from omnia.core.intelligence.assistant.tools.collection.list_decks import (
    DECKS_REF,
    ListDecksTool,
)
from omnia.core.intelligence.assistant.tools.collection.note_text import NoteText
from omnia.core.intelligence.assistant.tools.collection.search_notes import (
    SearchNotesTool,
)

__all__ = [
    "DECKS_REF",
    "DeckStatsTool",
    "GetNoteTool",
    "GetTemplatesTool",
    "ListDecksTool",
    "NoteText",
    "SearchNotesTool",
]
