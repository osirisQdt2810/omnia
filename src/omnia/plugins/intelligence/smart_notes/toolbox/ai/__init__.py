"""The ``ai`` tool: smart_notes' provider-backed generation, packaged as one tool.

:class:`AiTool` (``tool``) delegates, per kind, to the engine's generators. On the user-tool
surface (ADR-039): the path ``toolbox.ai`` and what it exports stay where they are.

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

from omnia.plugins.intelligence.smart_notes.toolbox.ai.tool import AiTool

__all__ = ["AiTool"]
