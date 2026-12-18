"""The one-call answer over passages retrieved first (ADR-047).

:class:`WorkflowTurn` (``workflow_turn``), the way of answering used when the provider cannot
call tools.

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

from omnia.core.intelligence.assistant.answering.one_call.workflow_turn import (
    WorkflowTurn,
)

__all__ = ["WorkflowTurn"]
