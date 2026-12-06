"""The agent's evaluation (ADR-070): the eval set's agent items, scripted or against a model.

- ``agent_eval``: :class:`AgentEval`, the items answered through the whole Assistant, and the
  table.
- ``scripted_agent``: :class:`ScriptedAgent`, a tool-calling model with no network.
- ``memory_collection``: :class:`MemoryCollection`, a small synthetic collection in memory.
"""

from __future__ import annotations

from scripts.evaluation.agent.agent_eval import AgentEval, AgentRow
from scripts.evaluation.agent.memory_collection import MemoryCollection
from scripts.evaluation.agent.scripted_agent import ScriptedAgent

__all__ = ["AgentEval", "AgentRow", "MemoryCollection", "ScriptedAgent"]
