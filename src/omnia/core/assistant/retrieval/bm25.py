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
from collections.abc import Sequence
from typing import ClassVar


class Bm25Index:
    """Scores documents (term lists) against a query (a term list).

    Args:
        docs: One term list per document; a document's index is its position here.
    """

    K1: ClassVar[float] = 1.2
    B: ClassVar[float] = 0.75

    def __init__(self, docs: Sequence[Sequence[str]]) -> None:
        self._tfs = [Counter(doc) for doc in docs]
        self._lengths = [len(doc) for doc in docs]
        self._n = len(docs)
        self._avg = (sum(self._lengths) / self._n) if self._n else 0.0
        df: Counter[str] = Counter()
        for tf in self._tfs:
            df.update(tf.keys())
        self._df = df
        # Which documents hold a term, so a query reads only those (not every document).
        self._postings: dict[str, list[int]] = {}
        for index, tf in enumerate(self._tfs):
            for term in tf:
                self._postings.setdefault(term, []).append(index)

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
        return term in self._df

    def idf(self, term: str) -> float:
        """How rare ``term`` is; a term no document holds weighs :attr:`max_idf`."""
        return self._idf_of(self._df.get(term, 0))

    def scores(self, query: Sequence[str]) -> list[tuple[int, float]]:
        """``(document index, score)`` for every document that holds a query term, best first.

        Ties keep the documents' order, so the same query always ranks the same way.
        """
        totals: dict[int, float] = {}
        for term in set(query):
            postings = self._postings.get(term)
            if not postings:
                continue
            idf = self.idf(term)
            for index in postings:
                tf = self._tfs[index][term]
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
