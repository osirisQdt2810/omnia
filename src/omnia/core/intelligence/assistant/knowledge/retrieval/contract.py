"""What finds the passages a question is about: the seam a ranking strategy plugs into."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass

from omnia.core.intelligence.assistant.knowledge.passage import Passage


@dataclass(frozen=True)
class Hit:
    """One passage found for a question, with how well it matched (higher is better)."""

    passage: Passage
    score: float


class Retriever(ABC):
    """Finds the passages a question is about, best first.

    BM25 (:class:`~.lexical.LexicalRetriever`) is the one strategy today; a semantic re-ranker
    would be a second subclass wrapping it, with no change to its callers.
    """

    @abstractmethod
    def search(self, query: str, *, k: int) -> list[Hit]:
        """At most ``k`` passages for ``query``, best first, one per guide section."""
