"""The tools one question's agent may call, chosen by what the learner lets it read (ADR-070).

* always: ``search_guides`` and ``search_code`` (Omnia's own knowledge);
* while the learner shares their collection ("Use my collection"): ``list_decks``,
  ``deck_stats`` and ``get_templates``;
* and while they let the Assistant read their cards: ``search_notes`` and ``get_note``.

A follow-up's searches lean on its thread (:class:`~..answering.follow_up.ThreadFocus`): a
query that names no feature searches the thread's, its words weighing less.

Built per question, into a READ-ONLY :class:`~omnia.core.intelligence.assistant.agent.ToolRegistry`: a tool that could
write is refused at registration, whatever is added here later.

Pure: no ``aqt``/``anki``.
"""

from __future__ import annotations

from typing import Optional

from omnia.core.intelligence.assistant.agent import ToolRegistry
from omnia.core.intelligence.assistant.answering.follow_up import ThreadFocus
from omnia.core.intelligence.assistant.answering.prompting.source_ledger import (
    SourceLedger,
)
from omnia.core.intelligence.assistant.collection.context import CollectionContext
from omnia.core.intelligence.assistant.knowledge.knowledge_base import KnowledgeBase
from omnia.core.intelligence.assistant.knowledge.topics import TopicResolver
from omnia.core.intelligence.assistant.tools.collection import (
    DeckStatsTool,
    GetNoteTool,
    GetTemplatesTool,
    ListDecksTool,
    SearchNotesTool,
)
from omnia.core.intelligence.assistant.tools.knowledge import (
    SearchCodeTool,
    SearchGuidesTool,
)

#: What the tools may read of the collection, as the prompt's rules name it.
NONE, DECKS, CARDS = "guides", "decks", "cards"


class AssistantToolbox:
    """Builds a question's tools (see the module docstring).

    Args:
        knowledge: The guides' and the code's indexes.
        topics: Finds the features a query names (none: nothing is reserved).
    """

    def __init__(
        self, knowledge: KnowledgeBase, topics: Optional[TopicResolver] = None
    ) -> None:
        self._knowledge = knowledge
        self._topics = topics

    @staticmethod
    def reach(collection: Optional[CollectionContext]) -> str:
        """What the tools may read for this question: ``guides``, ``decks`` or ``cards``."""
        if collection is None:
            return NONE
        return CARDS if collection.include_cards else DECKS

    def registry(
        self,
        ledger: SourceLedger,
        *,
        collection: Optional[CollectionContext],
        language: str,
        thread: Optional[ThreadFocus] = None,
    ) -> ToolRegistry:
        """The read-only tools for one question, their results joining ``ledger`` (a
        follow-up's searches leaning on its ``thread``)."""
        thread = thread or ThreadFocus()
        registry = ToolRegistry(read_only=True)
        registry.register(
            SearchGuidesTool(
                ledger,
                self._knowledge,
                topics=self._topics,
                language=language,
                thread=thread,
            )
        )
        registry.register(
            SearchCodeTool(ledger, self._knowledge, topics=self._topics, thread=thread)
        )
        if collection is None:
            return registry
        registry.register(ListDecksTool(ledger, collection))
        registry.register(DeckStatsTool(ledger, collection))
        registry.register(GetTemplatesTool(ledger, collection))
        if collection.include_cards:
            registry.register(SearchNotesTool(ledger, collection))
            registry.register(GetNoteTool(ledger, collection))
        return registry
