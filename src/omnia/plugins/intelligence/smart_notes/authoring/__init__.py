"""Prompt authoring for smart-notes: auto-smart inference + rough-prompt refinement.

- ``author``: :class:`PromptAuthor`, the authoring actions over an injected LLM.
- ``prompts``: one pure prompt class per authoring task (message + reply parse).
- ``tool_author``: :class:`ToolAuthor`, a user tool written by the model.
- ``models``, ``persona``: the value objects, and the system prompts.

Re-exports the authoring public surface so callers import from ``smart_notes.authoring``
rather than its submodules. No Anki imports — pure logic, unit-tested headless.
"""

from __future__ import annotations

from omnia.plugins.intelligence.smart_notes.authoring.author import PromptAuthor
from omnia.plugins.intelligence.smart_notes.authoring.models import (
    AutoSmartDep,
    AutoSmartField,
    EdgeChange,
    EdgeKinding,
    PromptRewrite,
)
from omnia.plugins.intelligence.smart_notes.authoring.persona import (
    DEPENDENCY_CLASSIFIER_SYSTEM,
    FLASHCARD_EXPERT_SYSTEM,
)
from omnia.plugins.intelligence.smart_notes.authoring.prompts import (
    AutoSmartPrompt,
    DependencyKindsPrompt,
    EdgeChangePrompt,
    ImprovePrompt,
    PopoverPrompt,
    apply_auto_smart,
    candidate_fields,
)
from omnia.plugins.intelligence.smart_notes.authoring.tool_author import (
    ToolAuthor,
    build_user_tool_message,
    parse_user_tool_reply,
    user_tool_system_prompt,
)

__all__ = [
    "DEPENDENCY_CLASSIFIER_SYSTEM",
    "FLASHCARD_EXPERT_SYSTEM",
    "AutoSmartDep",
    "AutoSmartField",
    "AutoSmartPrompt",
    "DependencyKindsPrompt",
    "EdgeChange",
    "EdgeChangePrompt",
    "EdgeKinding",
    "ImprovePrompt",
    "PopoverPrompt",
    "PromptAuthor",
    "PromptRewrite",
    "ToolAuthor",
    "apply_auto_smart",
    "build_user_tool_message",
    "candidate_fields",
    "parse_user_tool_reply",
    "user_tool_system_prompt",
]
