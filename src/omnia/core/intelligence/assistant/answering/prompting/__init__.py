"""What the model is sent, and how its answer is read back (pure).

* :mod:`.budget` — :class:`ContextBudget`, how much every model is shown;
* :mod:`.conversation` — :class:`Turn`, one earlier turn as the next question is read with it;
* :mod:`.chat_history` — :class:`ChatHistory`, the earlier turns as chat messages, fitted;
* :mod:`.setup_snapshot` — :class:`SetupSnapshot`, the learner's setup under a strict allowlist;
* :mod:`.builder` — :class:`PromptBuilder`, the rules, the facts, the sources, the question;
* :mod:`.reply_parser` — :class:`ReplyParser`, the answer's sentinel, paragraphs and markers;
* :mod:`.source_ledger` — :class:`SourceLedger`, every source an answer may cite, by marker.

Modules:

- ``budget``: How much the model is shown and allowed to write: the same for every model
  (ADR-058).
- ``conversation``: One earlier turn: its words, and the passages its answer cited.
- ``chat_history``: The earlier turns as chat messages, verbatim, the oldest dropped first to
  fit the budget.
- ``builder``: The prompt: strict rules in the system message, the earlier turns as messages,
  the facts as the cacheable prefix, then the sources, the learner's collection, the setup and
  the question.
- ``reply_parser``: What the model wrote, read back: its sentinel, or its paragraphs and what
  each one cites.
- ``setup_snapshot``: The learner's setup as the model may see it: a strict allowlist.
- ``source_ledger``: Every source one answer may cite, under its marker, and what a citation of
  it is checked against (the prompt's sources and the agent's tool results, ADR-070).
"""

from __future__ import annotations

from omnia.core.intelligence.assistant.answering.prompting.budget import ContextBudget
from omnia.core.intelligence.assistant.answering.prompting.builder import (
    AssistantPrompt,
    OwnKnowledge,
    PromptBuilder,
    SourceSlot,
)
from omnia.core.intelligence.assistant.answering.prompting.chat_history import (
    ChatHistory,
)
from omnia.core.intelligence.assistant.answering.prompting.conversation import Turn
from omnia.core.intelligence.assistant.answering.prompting.reply_parser import (
    GENERAL,
    NO_ANSWER,
    OUT_OF_SCOPE,
    ModelReply,
    Paragraph,
    ReplyParser,
)
from omnia.core.intelligence.assistant.answering.prompting.setup_snapshot import (
    SELF_HOSTED,
    SetupSnapshot,
)
from omnia.core.intelligence.assistant.answering.prompting.source_ledger import (
    OWN_TEXT,
    SourceLedger,
)

__all__ = [
    "GENERAL",
    "NO_ANSWER",
    "OUT_OF_SCOPE",
    "OWN_TEXT",
    "SELF_HOSTED",
    "AssistantPrompt",
    "ChatHistory",
    "ContextBudget",
    "ModelReply",
    "OwnKnowledge",
    "Paragraph",
    "PromptBuilder",
    "ReplyParser",
    "SetupSnapshot",
    "SourceLedger",
    "SourceSlot",
    "Turn",
]
