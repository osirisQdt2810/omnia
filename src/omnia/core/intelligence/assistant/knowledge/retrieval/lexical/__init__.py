"""Lexical retrieval: BM25 over the passages, one hit per guide section (stdlib only).

* :mod:`.lexical_retriever` — :class:`LexicalRetriever`, the ranking strategy;
* :mod:`.bm25` — :class:`Bm25Index`, Okapi BM25 over term lists.

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

from omnia.core.intelligence.assistant.knowledge.retrieval.lexical.bm25 import Bm25Index
from omnia.core.intelligence.assistant.knowledge.retrieval.lexical.lexical_retriever import (
    LexicalRetriever,
)

__all__ = ["Bm25Index", "LexicalRetriever"]
