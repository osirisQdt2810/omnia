"""Okapi BM25 over term lists, in pure Python (stdlib only).

BM25 before embeddings (the plan's Part 3): the guides are about 600 KB, a few thousand
passages, and their vocabulary is the vocabulary a learner asks in — feature names, Anki's
buttons, the settings' words. An exact-term ranking finds the right section, works offline,
needs no model download, and gives scores the scope guard can reason about. Semantic re-ranking
can sit on top later (``Retriever`` is the seam), never in place of it.

The formula is the textbook one, with Lucene's non-negative idf::

    idf(t)   = ln(1 + (N - df(t) + 0.5) / (df(t) + 0.5))
    score(d) = Σ idf(t) · tf(t,d)·(K1+1) / (tf(t,d) + K1·(1 - B + B·|d|/avgdl))
"""

from __future__ import annotations

import math
from collections import Counter
from collections.abc import Mapping, Sequence
from typing import ClassVar, Optional


class Bm25Index:
    """Scores documents (term lists) against a query (a term list).

    Args:
        docs: One term list per document; a document's index is its position here.
    """

    K1: ClassVar[float] = 1.2
    B: ClassVar[float] = 0.75

    def __init__(self, docs: Sequence[Sequence[str]]) -> None:
        self._lengths = [len(doc) for doc in docs]
        self._n = len(docs)
        self._avg = (sum(self._lengths) / self._n) if self._n else 0.0
        # Which documents hold a term, and how often: ``term -> [(document, tf), ...]``. The
        # one structure a query reads, and the only one kept: a Counter per document as well
        # cost Omnia's own code (some 6,000 passages, ADR-069) about 60 MB more for nothing.
        self._postings: dict[str, list[tuple[int, int]]] = {}
        for index, doc in enumerate(docs):
            for term, tf in Counter(doc).items():
                self._postings.setdefault(term, []).append((index, tf))

    @property
    def size(self) -> int:
        """How many documents are indexed."""
        return self._n

    @property
    def max_idf(self) -> float:
        """The idf of a term no document holds: the most a term can weigh."""
        return self._idf_of(0)

    def has(self, term: str) -> bool:
        """Whether any document holds ``term``."""
        return term in self._postings

    def idf(self, term: str) -> float:
        """How rare ``term`` is; a term no document holds weighs :attr:`max_idf`."""
        return self._idf_of(len(self._postings.get(term, ())))

    def scores(
        self, query: Sequence[str], weights: Optional[Mapping[str, float]] = None
    ) -> list[tuple[int, float]]:
        """``(document index, score)`` for every document that holds a query term, best first.

        ``weights`` scales a term's part of the score (1 for a term it does not name): a
        follow-up's words from the thread weigh less than its own. Ties keep the documents'
        order, so the same query always ranks the same way.
        """
        totals: dict[int, float] = {}
        for term in set(query):
            postings = self._postings.get(term)
            if not postings:
                continue
            idf = self.idf(term) * (weights.get(term, 1.0) if weights else 1.0)
            for index, tf in postings:
                norm = self.K1 * (
                    1 - self.B + self.B * self._lengths[index] / self._avg
                )
                totals[index] = totals.get(index, 0.0) + idf * tf * (self.K1 + 1) / (
                    tf + norm
                )
        return sorted(totals.items(), key=lambda item: (-item[1], item[0]))

    def _idf_of(self, df: int) -> float:
        if not self._n:
            return 0.0
        return math.log(1 + (self._n - df + 0.5) / (df + 0.5))
