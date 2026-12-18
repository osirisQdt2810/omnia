"""``list_decks``: the learner's decks and what each has due today (ADR-070).

One passage, kind ``deck`` ("Your decks"): a line per deck, its name quoted (a name that reads as
an instruction is withheld), its cards and today's new, learning and review counts. Parents come
before their subdecks, as the deck list shows them.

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
from omnia.core.intelligence.assistant.knowledge.passage import Passage, SourceRef
from omnia.core.intelligence.assistant.tools.contract import AssistantTool
from omnia.core.language.i18n import Text

#: The source every deck list is cited as.
DECKS_REF = SourceRef(
    kind="deck",
    key="",
    path="",
    section=0,
    title="Your decks",
    doc_title="Your decks",
)


class ListDecksTool(AssistantTool):
    """Lists the decks (see the module docstring).

    Args:
        ledger: The question's sources.
        collection: The question's reads of the collection.
    """

    name = "list_decks"
    description = (
        "List the learner's decks: each deck's cards, and the new, learning and review cards "
        "it has due today. Use it to find a deck's exact name."
    )
    parameters: ClassVar[Mapping[str, Any]] = {"type": "object", "properties": {}}
    progress = Text("Listing your decks…", "Đang liệt kê các deck của bạn…")
    #: The most decks listed (the rest are counted).
    MAX_DECKS: ClassVar[int] = 40

    def __init__(self, ledger: SourceLedger, collection: CollectionContext) -> None:
        super().__init__(ledger)
        self._collection = collection

    def run(self, arguments: Mapping[str, Any]) -> ToolResult:
        """Every deck, with today's counts."""
        decks = list(self._collection.read(lambda view: view.decks()))
        if not decks:
            return ToolResult("The collection has no deck.")
        lines = [
            f"{quoted(deck.name)}: {deck.cards} cards; due today {deck.new} new, "
            f"{deck.learning} learning, {deck.review} review"
            + (" (a filtered deck)" if deck.filtered else "")
            for deck in decks[: self.MAX_DECKS]
        ]
        if len(decks) > self.MAX_DECKS:
            lines.append(f"(and {len(decks) - self.MAX_DECKS} more decks)")
        passage = Passage(
            id="deck:*", ref=DECKS_REF, language="", text="\n".join(lines)
        )
        result = self.cite([passage], cut=len(passage.text))
        return replace(result, truncated=len(decks) > self.MAX_DECKS)
