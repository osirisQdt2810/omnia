"""Finding the passages a question is about (pure, stdlib only).

* :mod:`.tokenizer` — :class:`Tokenizer`, text as search terms in EN and VI;
* :mod:`.bm25` — :class:`Bm25Index`, Okapi BM25 over term lists;
* :mod:`.retriever` — :class:`Retriever`, the ranking seam, and :class:`Hit`;
* :mod:`.lexical` — :class:`LexicalRetriever`, BM25 over the passages, one hit per section;
* :mod:`.picker` — :class:`PassagePicker`, the passages one answer is shown, pool by pool.

Modules:

- ``bm25``: Okapi BM25 over term lists, in pure Python.
- ``lexical``: BM25 retrieval over the passages, one hit per guide section.
- ``picker``: The passages one answer is shown: each named topic first, then the best of the
  rest, per pool.
- ``retriever``: What finds the passages a question is about: the seam a ranking strategy plugs
  into.
- ``tokenizer``: Text as search terms, the same way for a guide and a question, in English and
  Vietnamese.
"""

from __future__ import annotations

from omnia.core.assistant.retrieval.bm25 import Bm25Index
from omnia.core.assistant.retrieval.lexical import LexicalRetriever
from omnia.core.assistant.retrieval.picker import PassagePicker, Pool
from omnia.core.assistant.retrieval.retriever import Hit, Retriever
from omnia.core.assistant.retrieval.tokenizer import Tokenizer, fold

__all__ = [
    "Bm25Index",
    "Hit",
    "LexicalRetriever",
    "PassagePicker",
    "Pool",
    "Retriever",
    "Tokenizer",
    "fold",
]
