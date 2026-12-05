"""The Omnia Assistant's logic: answers about Omnia and Anki, from the guides and the collection.

Pure logic and services (ADR-047); the pane is ``gui/assistant``. Nothing here imports
``aqt``/``anki``, nor a plugin: plugin facts come from the registry, sample guides through a
``core.services`` capability, guides through ``core/guides``.

* :mod:`.knowledge` — the guides as passages, the facts sheet, the Anki manual's links;
* :mod:`.retrieval` — finding the passages a question is about (BM25);
* :mod:`.knowledge_base` — :class:`KnowledgeBase`, the index, rebuilt when a guide changes;
* :mod:`.collection` — the learner's own collection as read-only, size-bounded facts (ADR-058);
* :mod:`.guard` — the guardrails before, during and after the model call;
* :mod:`.prompting` — the budget, the thread, the setup, the prompt, the answer read back;
* :mod:`.model_chooser` — :class:`AssistantModelChooser`, which model answers;
* :mod:`.settings` — :class:`AssistantSettings`, ``[assistant]`` ("Use my collection", "Include
  card contents");
* :mod:`.reply` — :class:`AssistantReply` and the streamed events;
* :mod:`.service` — :class:`AssistantService`, one question → one guarded, cited answer.

Modules:

- ``knowledge_base``: The Assistant's index of every passage, rebuilt only when a guide changed.
- ``model_chooser``: Which model answers the Assistant: the learner's choice, the local runtime,
  the default, or none.
- ``reply``: What the Assistant answers, and the events an answer arrives in while it streams.
- ``service``: One question → one guarded, cited answer, streamed as events (the Assistant's
  service).
- ``settings``: The Assistant's own settings: ``[assistant]`` in ``features.toml`` (synced).
"""

from __future__ import annotations

from omnia.core.assistant.knowledge_base import KnowledgeBase, QueryStats
from omnia.core.assistant.model_chooser import (
    CONSUMER,
    NEEDS_SETUP,
    READY,
    STOPPED,
    AssistantModelChooser,
    ModelPick,
)
from omnia.core.assistant.reply import (
    AnswerEvent,
    AssistantReply,
    Begin,
    Chunk,
    Citation,
    Final,
    ReplyKind,
)
from omnia.core.assistant.service import COLLECTION_REF, FACTS_REF, AssistantService
from omnia.core.assistant.settings import AssistantSettings

__all__ = [
    "COLLECTION_REF",
    "CONSUMER",
    "FACTS_REF",
    "NEEDS_SETUP",
    "READY",
    "STOPPED",
    "AnswerEvent",
    "AssistantModelChooser",
    "AssistantReply",
    "AssistantService",
    "AssistantSettings",
    "Begin",
    "Chunk",
    "Citation",
    "Final",
    "KnowledgeBase",
    "ModelPick",
    "QueryStats",
    "ReplyKind",
]
