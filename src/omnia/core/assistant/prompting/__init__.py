"""What the model is sent, and how its answer is read back (pure).

* :mod:`.budget` — :class:`ContextBudget`, how much a local or a cloud model is shown;
* :mod:`.conversation` — :class:`Conversation` and :class:`Turn`, the thread a follow-up leans on;
* :mod:`.setup_snapshot` — :class:`SetupSnapshot`, the learner's setup under a strict allowlist;
* :mod:`.prompt_builder` — :class:`PromptBuilder`, the rules, the facts, the sources, the question;
* :mod:`.reply_parser` — :class:`ReplyParser`, the answer's sentinel, paragraphs and markers.
"""

from __future__ import annotations

from omnia.core.assistant.prompting.budget import ContextBudget
from omnia.core.assistant.prompting.conversation import Conversation, Turn
from omnia.core.assistant.prompting.prompt_builder import (
    AssistantPrompt,
    PromptBuilder,
    SourceSlot,
)
from omnia.core.assistant.prompting.reply_parser import (
    GENERAL,
    NO_ANSWER,
    OUT_OF_SCOPE,
    ModelReply,
    Paragraph,
    ReplyParser,
)
from omnia.core.assistant.prompting.setup_snapshot import SELF_HOSTED, SetupSnapshot

__all__ = [
    "GENERAL",
    "NO_ANSWER",
    "OUT_OF_SCOPE",
    "SELF_HOSTED",
    "AssistantPrompt",
    "ContextBudget",
    "Conversation",
    "ModelReply",
    "Paragraph",
    "PromptBuilder",
    "ReplyParser",
    "SetupSnapshot",
    "SourceSlot",
    "Turn",
]
