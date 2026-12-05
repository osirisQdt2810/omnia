"""BM25 retrieval over the guides' passages, one hit per guide section."""

from __future__ import annotations

from collections.abc import Sequence

from omnia.core.assistant.knowledge.passage import Passage
from omnia.core.assistant.retrieval.bm25 import Bm25Index
from omnia.core.assistant.retrieval.retriever import Hit, Retriever
from omnia.core.assistant.retrieval.tokenizer import Tokenizer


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
    """

    def __init__(self, passages: Sequence[Passage], tokenizer: Tokenizer) -> None:
        self._passages = list(passages)
        self._tokenizer = tokenizer
        self._index = Bm25Index(
            [
                tokenizer.index_terms(
                    f"{passage.ref.doc_title}\n{passage.ref.title}\n{passage.text}"
                )
                for passage in self._passages
            ]
        )

    @property
    def index(self) -> Bm25Index:
        """The BM25 index (the scope guard reads its idf)."""
        return self._index

    def search(self, query: str, *, k: int) -> list[Hit]:
        """At most ``k`` passages for ``query``, best first, one per guide section."""
        if k <= 0:
            return []
        hits: list[Hit] = []
        seen: set[tuple[str, str, int]] = set()
        for index, score in self._index.scores(self._tokenizer.terms(query)):
            passage = self._passages[index]
            section = (passage.ref.kind, passage.ref.path, passage.ref.section)
            if section in seen:
                continue
            seen.add(section)
            hits.append(Hit(passage, score))
            if len(hits) == k:
                break
        return hits
