"""Generation tools: the ordered, per-field strategies the pipeline runs.

Re-exports the tool seam (contract, registry, pipeline) and the user-tool machinery
(``smart_notes.toolbox.user``) so callers import from ``smart_notes.engine.tools`` rather than
its submodules, and imports every shipped tool module (``smart_notes.toolbox``) so its
``@register_tool`` runs at package import — the registry is empty until they do (the same
trick as ``core/intelligence/providers/tts/__init__.py`` and ``plugins/__init__.py``).

A user-tool surface (ADR-039, ADR-078): tools import this package, :mod:`.base`,
:mod:`.registry` and :mod:`.pipeline` by path, so those keep what they export, the shipped
tool modules' names (``ai``, ``cloze``, ``cloze_audio``,
``picture_text``) included.
"""

from __future__ import annotations

from omnia.plugins.intelligence.smart_notes.engine.tools.base import (
    INPUT_KIND_EXTENSIONS,
    INPUT_KINDS,
    TEXT_INPUT,
    Empty,
    NotApplicable,
    Produced,
    Tool,
    ToolContext,
    ToolError,
    ToolOutcome,
    ToolRequest,
    resolve_media_dir,
)
from omnia.plugins.intelligence.smart_notes.engine.tools.pipeline import (
    AttemptStatus,
    GenerationPipeline,
    PipelineResult,
    ToolAttempt,
    ToolChainError,
    summarize_attempts,
)
from omnia.plugins.intelligence.smart_notes.engine.tools.registry import (
    TOOL_REGISTRY,
    get_tool,
    register_tool,
    registered_tools,
    resolve_tool,
    tool_referenced_fields,
    tool_required_params,
    tools_catalog,
    unregister_tool,
)

# Import every builtin tool module for its registration side effect (the registry is populated
# by these imports, in this order).
from omnia.plugins.intelligence.smart_notes.toolbox import (
    ai,
    cloze,
    cloze_audio,
    picture_text,
)
from omnia.plugins.intelligence.smart_notes.toolbox.ai import AiTool
from omnia.plugins.intelligence.smart_notes.toolbox.cloze import (
    FORMATS,
    ClozeParams,
    ClozeRewriter,
    ClozeTool,
    cloze_format,
)
from omnia.plugins.intelligence.smart_notes.toolbox.cloze_audio import (
    ClozeAudioParams,
    ClozeAudioTool,
    ClozeMaskPlanner,
    MaskedAudioBuilder,
    MaskedSpeech,
    SidecarCodec,
    SpeechCodec,
    WavCodec,
)
from omnia.plugins.intelligence.smart_notes.toolbox.picture_text import (
    PictureTextTool,
)
from omnia.plugins.intelligence.smart_notes.toolbox.user.guard import (
    ImportGuard,
    risky_operations,
)
from omnia.plugins.intelligence.smart_notes.toolbox.user.loader import (
    UserToolLoad,
    UserToolLoader,
)
from omnia.plugins.intelligence.smart_notes.toolbox.user.naming import (
    USER_TOOL_PREFIX,
    UserToolError,
    is_user_tool,
    slugify,
    user_tool_name,
    validate_slug,
)
from omnia.plugins.intelligence.smart_notes.toolbox.user.source import UserToolSource
from omnia.plugins.intelligence.smart_notes.toolbox.user.store import UserToolStore
from omnia.plugins.intelligence.smart_notes.toolbox.user.tester import (
    GENERATION_KINDS,
    SAMPLE_FIELD,
    ReviewGate,
    ToolInput,
    ToolTestResult,
    UserToolTester,
    declared_inputs,
)

__all__ = [
    "FORMATS",
    "GENERATION_KINDS",
    "INPUT_KINDS",
    "INPUT_KIND_EXTENSIONS",
    "SAMPLE_FIELD",
    "TEXT_INPUT",
    "TOOL_REGISTRY",
    "USER_TOOL_PREFIX",
    "AiTool",
    "AttemptStatus",
    "ClozeAudioParams",
    "ClozeAudioTool",
    "ClozeMaskPlanner",
    "ClozeParams",
    "ClozeRewriter",
    "ClozeTool",
    "Empty",
    "GenerationPipeline",
    "ImportGuard",
    "MaskedAudioBuilder",
    "MaskedSpeech",
    "NotApplicable",
    "PictureTextTool",
    "PipelineResult",
    "Produced",
    "ReviewGate",
    "SidecarCodec",
    "SpeechCodec",
    "Tool",
    "ToolAttempt",
    "ToolChainError",
    "ToolContext",
    "ToolError",
    "ToolInput",
    "ToolOutcome",
    "ToolRequest",
    "ToolTestResult",
    "UserToolError",
    "UserToolLoad",
    "UserToolLoader",
    "UserToolSource",
    "UserToolStore",
    "UserToolTester",
    "WavCodec",
    "ai",
    "cloze",
    "cloze_audio",
    "cloze_format",
    "declared_inputs",
    "get_tool",
    "is_user_tool",
    "picture_text",
    "register_tool",
    "registered_tools",
    "resolve_media_dir",
    "resolve_tool",
    "risky_operations",
    "slugify",
    "summarize_attempts",
    "tool_referenced_fields",
    "tool_required_params",
    "tools_catalog",
    "unregister_tool",
    "user_tool_name",
    "validate_slug",
]
