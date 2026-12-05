"""Finding the guide sections a question is about (pure, stdlib only).

* :mod:`.tokenizer` — :class:`Tokenizer`, text as search terms in EN and VI;
* :mod:`.bm25` — :class:`Bm25Index`, Okapi BM25 over term lists;
* :mod:`.retriever` — :class:`Retriever`, the ranking seam, and :class:`Hit`;
* :mod:`.lexical` — :class:`LexicalRetriever`, BM25 over the passages, one hit per section.
"""

from __future__ import annotations

from omnia.core.assistant.retrieval.bm25 import Bm25Index
from omnia.core.assistant.retrieval.lexical import LexicalRetriever
from omnia.core.assistant.retrieval.retriever import Hit, Retriever
from omnia.core.assistant.retrieval.tokenizer import Tokenizer, fold

__all__ = [
    "Bm25Index",
    "Hit",
    "LexicalRetriever",
    "Retriever",
    "Tokenizer",
    "fold",
]
