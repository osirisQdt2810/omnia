"""The Omnia Assistant's logic: answers about Omnia and Anki, grounded in the bundled guides.

Pure logic and services (ADR-047); the pane is ``gui/assistant``. Nothing here imports
``aqt``/``anki``, nor a plugin: plugin facts come from the registry, sample guides through a
``core.services`` capability, guides through ``core/guides``.

* :mod:`.knowledge` — the guides as passages, the facts sheet, the Anki manual's links;
* :mod:`.retrieval` — finding the passages a question is about (BM25);
* :mod:`.knowledge_base` — :class:`KnowledgeBase`, the index, rebuilt when a guide changes;
* :mod:`.guard` — the guardrails before, during and after the model call;
* :mod:`.prompting` — the budget, the thread, the setup, the prompt, the answer read back;
* :mod:`.model_chooser` — :class:`AssistantModelChooser`, which model answers;
* :mod:`.settings` — :class:`AssistantSettings`, ``[assistant]`` ("Use my setup");
* :mod:`.reply` — :class:`AssistantReply` and the streamed events;
* :mod:`.service` — :class:`AssistantService`, one question → one guarded, cited answer.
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
from omnia.core.assistant.service import FACTS_REF, AssistantService
from omnia.core.assistant.settings import AssistantSettings

__all__ = [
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
