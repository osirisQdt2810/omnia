"""Finding the passages a question is about (pure, stdlib only).

* :mod:`.tokenizer` — :class:`Tokenizer`, text as search terms in EN and VI;
* :mod:`.bm25` — :class:`Bm25Index`, Okapi BM25 over term lists;
* :mod:`.retriever` — :class:`Retriever`, the ranking seam, and :class:`Hit`;
* :mod:`.lexical` — :class:`LexicalRetriever`, BM25 over the passages, one hit per section;
* :mod:`.picker` — :class:`PassagePicker`, the passages one answer is shown, pool by pool;
* :mod:`.collection_passages` — :class:`CollectionPassages`, a template side or a note of the
  learner's collection as a passage (ADR-069);
* :mod:`.collection_index` — :class:`CollectionIndex`, those passages indexed and refreshed
  before each question, reading only what changed.

Modules:

- ``bm25``: Okapi BM25 over term lists, in pure Python.
- ``collection_index``: The collection's passages, indexed and refreshed before each question.
- ``collection_passages``: A template side or a note, as a passage the Assistant can cite.
- ``lexical``: BM25 retrieval over the passages, one hit per guide section.
- ``picker``: The passages one answer is shown: each named topic first, then the best of the
  rest, per pool.
- ``retriever``: What finds the passages a question is about: the seam a ranking strategy plugs
  into.
- ``tokenizer``: Text as search terms, the same way for a guide and a question, in English and
  Vietnamese.
"""

from __future__ import annotations

from omnia.core.intelligence.assistant.knowledge.retrieval.bm25 import Bm25Index
from omnia.core.intelligence.assistant.knowledge.retrieval.lexical import (
    LexicalRetriever,
)
from omnia.core.intelligence.assistant.knowledge.retrieval.picker import (
    PassagePicker,
    Pool,
)
from omnia.core.intelligence.assistant.knowledge.retrieval.retriever import (
    Hit,
    Retriever,
)
from omnia.core.intelligence.assistant.knowledge.retrieval.tokenizer import (
    Tokenizer,
    fold,
)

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
