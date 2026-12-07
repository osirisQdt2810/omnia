"""A generic tool-calling agent: the model decides which tools to call, reads, then answers.

The seam the Assistant's agent is built on (ADR-070), and any other AI feature may reuse: it
knows nothing of the Assistant, of plugins, of Anki. A feature supplies its tools and a model
that can call them (``LLMProvider.supports_tools``); the loop runs the conversation within a
policy and reports every step.

Modules:

- ``tool``: :class:`Tool`, one thing an agent can do, and :class:`ToolResult`, what it answered.
- ``registry``: :class:`ToolRegistry`, the tools of one run, and the check every call passes
  (read-only registries refuse any tool that writes).
- ``policy``: :class:`AgentPolicy`, the run's limits: rounds, calls, size, time, which tools.
- ``tracing``: :class:`AgentTrace`, each step a run took, for the log and the citations.
- ``events``: what a run yields while it works, and :class:`AgentOutcome`, how it ends.
- ``loop``: :class:`AgentLoop`, the ReAct loop itself.

Pure: no ``aqt``/``anki``, no ``plugins``.
"""

from __future__ import annotations

from omnia.core.intelligence.assistant.agent.events import (
    AgentEvent,
    AgentOutcome,
    RoundEnded,
    TextDelta,
    ToolFinished,
    ToolStarted,
)
from omnia.core.intelligence.assistant.agent.loop import (
    CUT_NOTE,
    AgentLoop,
    AgentStoppedError,
    ChatModel,
)
from omnia.core.intelligence.assistant.agent.policy import AgentPolicy
from omnia.core.intelligence.assistant.agent.registry import ToolRegistry
from omnia.core.intelligence.assistant.agent.tool import Tool, ToolResult
from omnia.core.intelligence.assistant.agent.tracing import AgentTrace, TraceStep

__all__ = [
    "CUT_NOTE",
    "AgentEvent",
    "AgentLoop",
    "AgentOutcome",
    "AgentPolicy",
    "AgentStoppedError",
    "AgentTrace",
    "ChatModel",
    "RoundEnded",
    "TextDelta",
    "Tool",
    "ToolFinished",
    "ToolRegistry",
    "ToolResult",
    "ToolStarted",
    "TraceStep",
]
