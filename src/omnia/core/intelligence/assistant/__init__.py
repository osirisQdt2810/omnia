"""The Omnia Assistant's logic: answers about Omnia and Anki, from the guides and the collection, and
about the language being studied or the card on screen, from the model's own knowledge (ADR-146).

Pure logic and services (ADR-047); the pane is ``gui/shell/assistant``. Nothing here imports
``aqt``/``anki``, nor a plugin: plugin facts come from the registry, sample guides through a
``core.components.services`` capability, guides through ``core/language/guides``.

* :mod:`.knowledge` — the guides, the samples and the code as passages, the facts sheet, the
  Anki manual's links, what a question names, the indexes over them (:class:`KnowledgeBase`)
  and finding the passages a question is about (``knowledge.retrieval``);
* :mod:`.grounding` — :class:`Grounding`, everything one answer is grounded in (ADR-069);
* :mod:`.collection` — the learner's own collection as read-only, size-bounded facts (ADR-058);
* :mod:`.guard` — the guardrails before, during and after the model call;
* :mod:`.answering` — the ways a question is answered (by the agent, in one call, small
  talk), a talk about a card in the language it teaches (``answering.talk``), and what the model
  is sent (``answering.prompting``);
* :mod:`.agent` — the generic tool-calling agent the Assistant runs (ADR-070);
* :mod:`.model_chooser` — :class:`AssistantModelChooser`, which model answers;
* :mod:`.settings` — :class:`AssistantSettings`, ``[assistant]`` ("Use my collection", "Let the
  Assistant read my cards");
* :mod:`.reply` — :class:`AssistantReply` and the streamed events;
* :mod:`.conversation_record` and :mod:`.conversation_store` — one conversation as the pane keeps
  and reopens it, and where conversations are kept (one JSON file each, on this computer only);
* :mod:`.tools` — the agent's read-only tools: guides, code, decks, templates, notes (ADR-070);
* :mod:`.service` — :class:`AssistantService`, one question → one guarded, cited answer, by a
  tool-calling agent (:mod:`.agent`) or in one call.

Modules:

- ``conversation_record``: One conversation: its turns as shown, what the next question is read
  with, and its JSON.
- ``conversation_store``: Where conversations are kept: one JSON file each, the newest 50 and
  every bookmarked one.
- ``grounding``: What one answer is grounded in: its passages of every kind, the facts, the
  setup, the prompt.
- ``model_chooser``: Which model answers the Assistant: the learner's choice, the local runtime,
  the default, or none.
- ``reply``: What the Assistant answers, and the events an answer arrives in while it streams.
- ``service``: :class:`AssistantService`, the flow from a question to a guarded, cited answer;
  the add-on's entry point.
- ``settings``: The Assistant's own settings: ``[assistant]`` in ``features.toml`` (synced).
"""

from __future__ import annotations

from omnia.core.intelligence.assistant.grounding import (
    COLLECTION_REF,
    FACTS_REF,
    Grounded,
    Grounding,
)
from omnia.core.intelligence.assistant.knowledge.knowledge_base import (
    KnowledgeBase,
    QueryStats,
)
from omnia.core.intelligence.assistant.model_chooser import (
    CONSUMER,
    NEEDS_SETUP,
    READY,
    STOPPED,
    AssistantModelChooser,
    ModelPick,
)
from omnia.core.intelligence.assistant.reply import (
    AnswerEvent,
    AssistantReply,
    Begin,
    Chunk,
    Citation,
    Final,
    ReplyKind,
    Step,
)
from omnia.core.intelligence.assistant.service import AssistantService
from omnia.core.intelligence.assistant.settings import AssistantSettings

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
    "Step",
]
