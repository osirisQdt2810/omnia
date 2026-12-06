"""One question → one guarded, cited answer, streamed as events (the Assistant's service).

The flow (ADR-047, ADR-070): the question is redacted and judged by the scope guard (a refusal,
small talk or a setup state is a ``Final`` with no model call), a model is chosen, and the
answer is written one of two ways — by a tool-calling agent when the provider can call tools,
in one call otherwise — then audited against every source it was shown.

Modules:

- ``assistant_service``: :class:`AssistantService`, the flow above; the add-on's entry point.
- ``answer_turn``: :class:`TurnRequest` and :class:`AnswerTurn`, what a way of answering needs
  and the ending every way shares.
- ``workflow_turn``: :class:`WorkflowTurn`, the one-call answer over passages retrieved first.
- ``agent_turn``: :class:`AgentTurn`, the agent's answer: a small pack, read-only tools, the
  audit.
- ``draft_stream``: :class:`DraftStream`, what of a streaming answer may be shown yet.
- ``small_talk``: :class:`SmallTalk`, a friendly reply to "hi", "ok" or "cảm ơn".

Pure: no ``aqt``/``anki``.
"""

from __future__ import annotations

from omnia.core.assistant.service.agent_turn import AgentTurn
from omnia.core.assistant.service.answer_turn import AnswerTurn, TurnRequest
from omnia.core.assistant.service.assistant_service import AssistantService
from omnia.core.assistant.service.draft_stream import DraftStream
from omnia.core.assistant.service.small_talk import SmallTalk
from omnia.core.assistant.service.workflow_turn import WorkflowTurn

__all__ = [
    "AgentTurn",
    "AnswerTurn",
    "AssistantService",
    "DraftStream",
    "SmallTalk",
    "TurnRequest",
    "WorkflowTurn",
]
