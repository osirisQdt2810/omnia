"""``search_notes``: the learner's notes an Anki search finds, with their fields and schedules.

The model writes an ordinary Anki search (``resilient``, ``Front:resilient``, ``tag:verbs``,
``is:due``, ``prop:ivl>30``, ``note:"Basic"``); a ``deck`` argument adds ``deck:"…"`` for it,
its name resolved as the deck list writes it. A search Anki cannot read is answered with Anki's
own reason, so the model can fix it. A search scoped to a field that finds nothing
(``Front:resilient`` on a note type whose field is ``Word``) is tried once more over every field,
and the head says so. The first :attr:`SearchNotesTool.MAX_LIMIT` notes at most
come back, each a passage (:class:`~.note_text.NoteText`) with its fields cut short and each
card's schedule; the head says how many matched in all (ADR-070).

Only offered while the learner lets the Assistant read their cards.

Pure: no ``aqt``/``anki``; the reads go through the question's ``CollectionContext``.
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import replace
from typing import Any, ClassVar

from omnia.core.intelligence.assistant.agent import ToolResult
from omnia.core.intelligence.assistant.answering.prompting.source_ledger import (
    SourceLedger,
)
from omnia.core.intelligence.assistant.collection.context import CollectionContext
from omnia.core.intelligence.assistant.tools.collection.note_text import NoteText
from omnia.core.intelligence.assistant.tools.contract import AssistantTool
from omnia.core.language.i18n import Text
from omnia.core.system import anki_compat

#: A term in single or typographic quotes, as a model quotes the learner's word ('resilient'):
#: Anki would search for the quotes too, so it is written in Anki's double quotes. Anchored to
#: word boundaries so an apostrophe inside a word (don't, it's) is never mistaken for one:
#: unanchored, "don't worry it's fine" became "don"t worry it"s fine" (unbalanced quotes, a
#: search Anki refuses).
_QUOTED = re.compile(
    r"(?<!\w)[\'\u2018\u2019\u201c\u201d]([^\'\u2018\u2019\u201c\u201d]+)"
    r"[\'\u2018\u2019\u201c\u201d](?!\w)"
)


#: A quoted text (kept whole), or a field's name before its term (``Front:``); Anki's own
#: keywords are not fields.
_FIELD_TERM = re.compile(
    r'"[^"]*"|(?<![^\s(-])(?!(?:deck|note|tag|is|prop|card|flag|nid|cid|rated|added|'
    r"edited|introduced|preset):)\w+:(?=\S)",
    re.I,
)


class SearchNotesTool(AssistantTool):
    """Searches the notes (see the module docstring).

    Args:
        ledger: The question's sources.
        collection: The question's reads of the collection.
    """

    name = "search_notes"
    description = (
        "Find the learner's notes with Anki's search syntax: a word (resilient) searches "
        'every field; also note:"Note type", tag:name, is:due, is:new, is:suspended, '
        "prop:ivl>30. Returns each note's fields and each card's schedule (due, interval, "
        "stability, recall, lapses). Use get_note for one note in full."
    )
    parameters: ClassVar[Mapping[str, Any]] = {
        "type": "object",
        "properties": {
            "query": {"type": "string", "description": "An Anki search."},
            "deck": {
                "type": "string",
                "description": "Only notes with cards in this deck (optional).",
            },
            "limit": {
                "type": "integer",
                "description": "How many notes to return, 1 to 10 (default 5).",
            },
        },
        "required": ["query"],
    }
    progress = Text(
        "Searching your notes for {query}…", "Đang tìm trong note của bạn: {query}…"
    )
    LIMIT: ClassVar[int] = 5
    MAX_LIMIT: ClassVar[int] = 10

    def __init__(self, ledger: SourceLedger, collection: CollectionContext) -> None:
        super().__init__(ledger)
        self._collection = collection
        self._writer = NoteText(field_chars=120, max_fields=4, budget=1200)

    def run(self, arguments: Mapping[str, Any]) -> ToolResult:
        """The notes the search finds, or Anki's reason it cannot read it."""
        query = _QUOTED.sub(r'"\1"', str(arguments["query"]).strip())
        limit = int(arguments.get("limit") or self.LIMIT)
        limit = max(1, min(self.MAX_LIMIT, limit))
        deck = str(arguments.get("deck") or "").strip()
        if deck:
            name = self._collection.resolver.best(deck, self._collection.names().decks)
            escaped = anki_compat.escape_search_term(name or deck)
            query = f'({query}) (deck:"{escaped}" or deck:"{escaped}::*")'
        try:
            ids, total = self._find(query, limit)
            head = ""
            unscoped = _FIELD_TERM.sub(
                lambda m: m.group(0) if m.group(0).startswith('"') else "", query
            )
            if not ids and unscoped != query:
                ids, total = self._find(unscoped, limit)
                head = f"No note matched {query}; the same words in any field: "
        except ValueError as exc:
            return ToolResult.failure(f"Anki could not read that search: {exc}")
        if not ids:
            return ToolResult(
                "No note matches that search. Try fewer or other words, or a field: "
                "Front:word."
            )
        details = self._collection.read(lambda view: view.note_details(ids))
        passages = [p for p in map(self._writer.passage, details) if p is not None]
        noun, verb = ("note", "matches") if total == 1 else ("notes", "match")
        head += f"{total} {noun} {verb}; showing {len(passages)}."
        result = self.cite(passages, head=head, cut=1200)
        return replace(result, truncated=total > len(ids))

    def _find(self, query: str, limit: int) -> tuple[tuple[int, ...], int]:
        return self._collection.read(lambda view: view.find_notes(query, limit))
