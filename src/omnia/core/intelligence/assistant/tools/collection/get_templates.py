"""``get_templates``: a note type's card templates — each card's front and back, and its styling.

The note type is found by its name or by one of its card templates' names ("mean2word"), however
written (:meth:`CollectionContext.templates`); the passages are the ones ADR-069's index holds,
each side withheld when it reads as an instruction. A ``card`` argument narrows it to one card
template. Each side is cut so the result fits one observation; the styling goes only when the
sides leave room (ADR-070).

Pure: no ``aqt``/``anki``; the reads go through the question's ``CollectionContext``.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import replace
from typing import Any, ClassVar

from omnia.core.intelligence.assistant.agent import ToolResult
from omnia.core.intelligence.assistant.answering.prompting.source_ledger import (
    SourceLedger,
)
from omnia.core.intelligence.assistant.collection.context import CollectionContext
from omnia.core.intelligence.assistant.collection.snapshot import quoted
from omnia.core.intelligence.assistant.knowledge.retrieval.tokenizer import fold
from omnia.core.intelligence.assistant.tools.contract import AssistantTool
from omnia.core.language.i18n import Text


class GetTemplatesTool(AssistantTool):
    """Reads a note type's templates (see the module docstring).

    Args:
        ledger: The question's sources.
        collection: The question's reads of the collection.
    """

    name = "get_templates"
    description = (
        "Read a note type's card templates: what each card's front and back show (fields, "
        "{{type:}} typing boxes, scripts) and its styling. Give the note type's name, or a "
        "card template's name such as mean2word."
    )
    parameters: ClassVar[Mapping[str, Any]] = {
        "type": "object",
        "properties": {
            "note_type": {
                "type": "string",
                "description": "The note type, or a card template's name.",
            },
            "card": {
                "type": "string",
                "description": "Only this card template (optional).",
            },
        },
        "required": ["note_type"],
    }
    progress = Text(
        "Reading the {note_type} template…", "Đang đọc template {note_type}…"
    )
    #: Characters one result may hold, and the bounds of one side's share.
    ROOM: ClassVar[int] = 3600
    MIN_SIDE: ClassVar[int] = 300
    MAX_SIDE: ClassVar[int] = 1500

    def __init__(self, ledger: SourceLedger, collection: CollectionContext) -> None:
        super().__init__(ledger)
        self._collection = collection

    def run(self, arguments: Mapping[str, Any]) -> ToolResult:
        """The named note type's templates, or why there are none."""
        written = str(arguments["note_type"])
        note_types, passages = self._collection.templates(written)
        if not passages:
            names = ", ".join(
                quoted(n) for n in self._collection.names().note_types[:12]
            )
            return ToolResult.failure(
                f"no note type or card template is called {quoted(written)}; "
                f"the note types are: {names or 'none'}"
            )
        # A card template asked for, by its own argument or as the name given: its sides only.
        wanted = fold(str(arguments.get("card") or "") or written).casefold().strip()
        styling = [p for p in passages if p.ref.title == "Styling"]
        sides = [p for p in passages if p.ref.title != "Styling"]
        chosen = [
            p
            for p in sides
            if fold(p.ref.title.rpartition(" › ")[0]).casefold().strip() == wanted
        ]
        sides = chosen or sides
        share = max(self.MIN_SIDE, min(self.MAX_SIDE, self.ROOM // max(1, len(sides))))
        used = sum(min(len(p.text), share) for p in sides)
        if styling and used + self.MIN_SIDE <= self.ROOM:
            sides += styling
        head = f"Note type {', '.join(quoted(n) for n in note_types)}:"
        result = self.cite(sides, head=head, cut=share)
        truncated = any(len(p.text) > share for p in sides) or len(sides) < len(
            passages
        )
        return replace(result, truncated=truncated)
