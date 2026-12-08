"""``search_code``: Omnia's code (and omnia-infer's and the clippers'), for exactly how a thing
works — an order, a threshold, a formula (ADR-070).

The code pool of :class:`~...knowledge.retrieval.PassagePicker`, searched with the code's own
words added for the learner's (:class:`~...knowledge.sources.CodeGlossary`), a named feature's
package first. The model is told to explain code in plain words; it quotes code only when the
learner asks for it. It is THE tool for what something does, computes or shows when the guides
do not say (ADR-081): a follow-up asking what a step is for, whether it is shown and what it
outputs was answered "the guides don't say" after a guide search alone. A follow-up's query that
names no feature searches its thread's (:meth:`ThreadFocus.lean`).

Pure: no ``aqt``/``anki``.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import replace
from typing import Any, ClassVar, Optional

from omnia.core.intelligence.assistant.agent import ToolResult
from omnia.core.intelligence.assistant.answering.follow_up import ThreadFocus
from omnia.core.intelligence.assistant.answering.prompting.source_ledger import (
    SourceLedger,
)
from omnia.core.intelligence.assistant.knowledge.knowledge_base import KnowledgeBase
from omnia.core.intelligence.assistant.knowledge.retrieval.picker import PassagePicker
from omnia.core.intelligence.assistant.knowledge.sources import CodeGlossary
from omnia.core.intelligence.assistant.knowledge.topics import TopicResolver, Topics
from omnia.core.intelligence.assistant.tools.base import AssistantTool
from omnia.core.language.i18n import Text


class SearchCodeTool(AssistantTool):
    """Searches the code (see the module docstring).

    Args:
        ledger: The question's sources.
        knowledge: The code's index.
        topics: Finds the features a query names (their package first).
        thread: How the question leans on its thread (a follow-up's topics and words).
    """

    name = "search_code"
    description = (
        "Search Omnia's source code for what something does and exactly how it works: its "
        "steps, what it computes or outputs (a number, its range), whether and where it is "
        "shown on screen, the order features grade in, a threshold, a formula, what a "
        "setting changes. Use it whenever the guides do not say, before answering that they "
        "don't. Write the query in English, with the feature's name (the code is English). "
        "Explain what you find in plain words."
    )
    parameters: ClassVar[Mapping[str, Any]] = {
        "type": "object",
        "properties": {
            "query": {
                "type": "string",
                "description": (
                    "What to look for, in English: the feature's name and what it does."
                ),
            }
        },
        "required": ["query"],
    }
    progress = Text(
        "Reading Omnia's code on {query}…", "Đang đọc code của Omnia về {query}…"
    )
    #: Pieces one search returns, and how much of each the model reads.
    K: ClassVar[int] = 3
    CUT: ClassVar[int] = 900

    def __init__(
        self,
        ledger: SourceLedger,
        knowledge: KnowledgeBase,
        *,
        topics: Optional[TopicResolver] = None,
        thread: Optional[ThreadFocus] = None,
    ) -> None:
        super().__init__(ledger)
        self._knowledge = knowledge
        self._topics = topics
        self._glossary = CodeGlossary(knowledge.tokenizer)
        self._thread = thread or ThreadFocus()

    def run(self, arguments: Mapping[str, Any]) -> ToolResult:
        """The best pieces of code for ``query``."""
        query = str(arguments["query"])
        named = self._topics.named(query) if self._topics else Topics()
        pool = self._thread.lean(self._knowledge.code_pool(self.K), named, code=True)
        pool = replace(
            pool,
            query=self._glossary.expand(query),
            context=self._glossary.expand(pool.context) if pool.context else "",
        )
        hits = PassagePicker().pick(query, [pool], language="en")
        if not hits:
            return ToolResult("No code matches that. Try the feature's name.")
        return self.cite([hit.passage for hit in hits[: self.K]], cut=self.CUT)
