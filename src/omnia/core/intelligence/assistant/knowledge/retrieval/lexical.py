"""BM25 retrieval over the guides' passages, one hit per guide section."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Optional

from omnia.core.intelligence.assistant.knowledge.passage import Passage
from omnia.core.intelligence.assistant.knowledge.retrieval.bm25 import Bm25Index
from omnia.core.intelligence.assistant.knowledge.retrieval.retriever import (
    Hit,
    Retriever,
)
from omnia.core.intelligence.assistant.knowledge.retrieval.tokenizer import Tokenizer


class LexicalRetriever(Retriever):
    """Ranks passages by BM25 on their words, their section's title and their page's title.

    A section's heading names its topic ("Watch out", "With Auto Flip"), so it is indexed
    with the passage, as is the page's title (the feature's name): a question naming the
    feature finds its sections even where their body never repeats the name.

    A long section is several passages with one reference, and a guide is indexed in both
    languages; a question finds each section once (its best passage), so the few passages the
    model is shown are a few different sections.

    Args:
        passages: Everything that can be found.
        tokenizer: Cuts the passages and the question into terms, the same way.
        pairs: Index adjacent word pairs too (the guides do; source code does not, see
            :meth:`Tokenizer.index_terms`).
    """

    def __init__(
        self, passages: Sequence[Passage], tokenizer: Tokenizer, *, pairs: bool = True
    ) -> None:
        self._passages = list(passages)
        self._tokenizer = tokenizer
        self._index = Bm25Index(
            [
                tokenizer.index_terms(
                    f"{passage.ref.doc_title}\n{passage.ref.title}\n{passage.text}",
                    pairs=pairs,
                )
                for passage in self._passages
            ]
        )
        self._variants: dict[tuple[str, str, int, int], dict[str, Passage]] = {}
        for passage in self._passages:
            self._variants.setdefault(passage.chunk, {})[passage.language] = passage

    @property
    def index(self) -> Bm25Index:
        """The BM25 index (the scope guard reads its idf)."""
        return self._index

    @property
    def size(self) -> int:
        """How many passages are indexed."""
        return len(self._passages)

    def scored(
        self, query: str, *, context: str = "", weight: float = 1.0
    ) -> list[Hit]:
        """Every passage that shares a term with ``query``, best first (no section merged).

        ``context``'s terms count too, each at ``weight`` of a query term's (a follow-up's
        thread, :class:`~.picker.Pool`); a term in both counts as the query's.
        """
        terms = self._tokenizer.terms(query)
        extra = [t for t in self._tokenizer.terms(context) if t not in set(terms)]
        weights = dict.fromkeys(extra, weight) if extra else None
        return [
            Hit(self._passages[index], score)
            for index, score in self._index.scores(terms + extra, weights)
        ]

    def variant(self, passage: Passage, language: str) -> Optional[Passage]:
        """The same piece of the same page in ``language``, or None when it has none."""
        return self._variants.get(passage.chunk, {}).get(language)

    def search(self, query: str, *, k: int) -> list[Hit]:
        """At most ``k`` passages for ``query``, best first, one per guide section."""
        if k <= 0:
            return []
        hits: list[Hit] = []
        seen: set[tuple[str, str, int]] = set()
        for hit in self.scored(query):
            passage, score = hit.passage, hit.score
            section = (passage.ref.kind, passage.ref.path, passage.ref.section)
            if section in seen:
                continue
            seen.add(section)
            hits.append(Hit(passage, score))
            if len(hits) == k:
                break
        return hits
