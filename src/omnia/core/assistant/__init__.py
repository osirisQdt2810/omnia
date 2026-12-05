"""The Omnia Assistant's logic: answers about Omnia and Anki, grounded in the bundled guides.

Pure logic and services (ADR-047); the pane is ``gui/assistant``. Nothing here imports
``aqt``/``anki``, nor a plugin: plugin facts come from the registry, sample guides through a
``core.services`` capability, guides through ``core/guides``.

* :mod:`.knowledge` — the guides as passages, the facts sheet, the Anki manual's links;
* :mod:`.retrieval` — finding the passages a question is about (BM25);
* :mod:`.knowledge_base` — :class:`KnowledgeBase`, the index, rebuilt when a guide changes.
"""

from __future__ import annotations

from omnia.core.assistant.knowledge_base import KnowledgeBase, QueryStats

__all__ = ["KnowledgeBase", "QueryStats"]
