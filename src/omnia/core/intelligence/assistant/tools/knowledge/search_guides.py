"""``search_guides``: Omnia's guides, searched the way an answer's own passages are (ADR-070).

The guide pool of :class:`~...knowledge.retrieval.PassagePicker`: the feature a query names first, then
the guides its pieces link to, then the best of the rest, in the answer's language where a page
has it. A section the prompt already carries keeps its marker. A follow-up's query that names no
feature searches its thread's (:meth:`ThreadFocus.lean`).

Pure: no ``aqt``/``anki``.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any, ClassVar, Optional

from omnia.core.intelligence.assistant.agent import ToolResult
from omnia.core.intelligence.assistant.answering.follow_up import ThreadFocus
from omnia.core.intelligence.assistant.answering.prompting.source_ledger import (
    SourceLedger,
)
from omnia.core.intelligence.assistant.knowledge.knowledge_base import KnowledgeBase
from omnia.core.intelligence.assistant.knowledge.retrieval.picker import PassagePicker
from omnia.core.intelligence.assistant.knowledge.topics import TopicResolver, Topics
from omnia.core.intelligence.assistant.tools.base import AssistantTool
from omnia.core.language.i18n import Text


class SearchGuidesTool(AssistantTool):
    """Searches the guides (see the module docstring).

    Args:
        ledger: The question's sources.
        knowledge: The guides' index.
        topics: Finds the features a query names (none: nothing is reserved).
        language: The answer's language (a page's translation is read when it has one).
        thread: How the question leans on its thread (a follow-up's topics and words).
    """

    name = "search_guides"
    description = (
        "Search Omnia's guides: what each feature does, its settings, how features combine, "
        "what to watch out for. Use it for any question about an Omnia feature. Name the "
        "feature in the query; for a follow-up, the feature the conversation is about."
    )
    parameters: ClassVar[Mapping[str, Any]] = {
        "type": "object",
        "properties": {
            "query": {
                "type": "string",
                "description": "What to look for, in a few words; name the features.",
            }
        },
        "required": ["query"],
    }
    progress = Text("Reading the guides on {query}…", "Đang đọc hướng dẫn về {query}…")
    #: Sections one search returns.
    K: ClassVar[int] = 3

    def __init__(
        self,
        ledger: SourceLedger,
        knowledge: KnowledgeBase,
        *,
        topics: Optional[TopicResolver] = None,
        language: str = "en",
        thread: Optional[ThreadFocus] = None,
    ) -> None:
        super().__init__(ledger)
        self._knowledge = knowledge
        self._topics = topics
        self._language = language
        self._thread = thread or ThreadFocus()

    def run(self, arguments: Mapping[str, Any]) -> ToolResult:
        """The best guide sections for ``query``."""
        query = str(arguments["query"])
        named = self._topics.named(query) if self._topics else Topics()
        pool = self._thread.lean(self._knowledge.guide_pool(self.K), named)
        hits = PassagePicker().pick(query, [pool], language=self._language)
        if not hits:
            return ToolResult(
                "No guide section matches that. Try other words, or a feature's name."
            )
        return self.cite([hit.passage for hit in hits[: self.K]])
