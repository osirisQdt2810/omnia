"""The pure smart-notes generation engine: rules, ordering, and provider-backed generators.

Re-exports the engine's public surface so callers import from ``smart_notes.engine`` rather
than its submodules. No Anki imports — the whole engine unit-tests headless.

* :mod:`.generators`, :mod:`.rules`, :mod:`.interpolation`, :mod:`.markdown` — a field's rule,
  its prompt and its generator; with this package and :mod:`.tools`, the import surface user
  tools rely on (ADR-039, moved once by ADR-078);
* :mod:`.dependencies` — how fields depend on each other: the graph, its consistency, the order,
  what an edit made stale;
* :mod:`.service`, :mod:`.note_run` — running the rules: the service, and one note's run;
* :mod:`.batching` — running one field across many notes in batched calls;
* :mod:`.account` — which model and keys a run's generators are built with;
* :mod:`.voice` — the language of a text and the voice it is read in;
* :mod:`.models` — the models the fields pin, and the settings with one pin cleared;
* :mod:`.tools` — the per-field tool chain; the tools themselves are ``toolbox``.

Modules:

- ``generators``: :class:`Generator` and :class:`GenerationResult`, a field's value from a provider.
- ``rules``: a field's rule: its type, prompt, provider and what it reads.
- ``interpolation``: a prompt's ``{field}`` references filled from the note.
- ``markdown``: a model's Markdown turned into the field's HTML.
- ``service``: :class:`GenerationService`, the rules of one note type run over a note.
- ``note_run``: :class:`NoteRun`, one note's run: its levels, its tools, its results.
- ``account``: which provider account and model a generator is built with.
"""

from __future__ import annotations

from omnia.plugins.intelligence.smart_notes.engine.batching import (
    SOLO_PLANNER,
    FieldBatchRunner,
    FieldWork,
    SoloPlanner,
    WavePlanner,
    WaveTask,
    run_wave,
)
from omnia.plugins.intelligence.smart_notes.engine.dependencies.consistency import (
    ConsistencyResult,
    NodeEdgeSet,
    validate_prompt_syntax,
)
from omnia.plugins.intelligence.smart_notes.engine.dependencies.graph import (
    FieldGraph,
    FieldNode,
    GraphEdge,
)
from omnia.plugins.intelligence.smart_notes.engine.dependencies.ordering import (
    SmartNotesCycleError,
    order_rule_levels,
    order_rules,
)
from omnia.plugins.intelligence.smart_notes.engine.generators import (
    GenerationResult,
    Generator,
    ImageGenerator,
    LanguageDetector,
    ResolvedVoice,
    TextGenerator,
    TTSGenerator,
)
from omnia.plugins.intelligence.smart_notes.engine.interpolation import (
    extract_field_refs,
    interpolate,
    validate_brace_syntax,
)
from omnia.plugins.intelligence.smart_notes.engine.markdown import (
    answer_to_html,
    convert_markdown_to_html,
)
from omnia.plugins.intelligence.smart_notes.engine.note_run import NoteRun
from omnia.plugins.intelligence.smart_notes.engine.rules import (
    applies_to_deck,
    blocking_prerequisites,
    compile_field_rule,
    compile_note_type_rules,
    dedupe_preserving_order,
    in_deck_scope,
    reconcile_field_deps,
    should_skip_rule,
)
from omnia.plugins.intelligence.smart_notes.engine.service import (
    BlockedField,
    FailedField,
    GenerationService,
)
from omnia.plugins.intelligence.smart_notes.engine.tools import (
    Empty,
    GenerationPipeline,
    NotApplicable,
    PipelineResult,
    Produced,
    Tool,
    ToolAttempt,
    ToolChainError,
    ToolContext,
    ToolError,
    ToolRequest,
    register_tool,
    resolve_tool,
    tools_catalog,
)

__all__ = [
    "SOLO_PLANNER",
    "BlockedField",
    "ConsistencyResult",
    "Empty",
    "FailedField",
    "FieldBatchRunner",
    "FieldGraph",
    "FieldNode",
    "FieldWork",
    "GenerationPipeline",
    "GenerationResult",
    "GenerationService",
    "Generator",
    "GraphEdge",
    "ImageGenerator",
    "LanguageDetector",
    "NodeEdgeSet",
    "NotApplicable",
    "NoteRun",
    "PipelineResult",
    "Produced",
    "ResolvedVoice",
    "SmartNotesCycleError",
    "SoloPlanner",
    "TTSGenerator",
    "TextGenerator",
    "Tool",
    "ToolAttempt",
    "ToolChainError",
    "ToolContext",
    "ToolError",
    "ToolRequest",
    "WavePlanner",
    "WaveTask",
    "answer_to_html",
    "applies_to_deck",
    "blocking_prerequisites",
    "compile_field_rule",
    "compile_note_type_rules",
    "convert_markdown_to_html",
    "dedupe_preserving_order",
    "extract_field_refs",
    "in_deck_scope",
    "interpolate",
    "order_rule_levels",
    "order_rules",
    "reconcile_field_deps",
    "register_tool",
    "resolve_tool",
    "run_wave",
    "should_skip_rule",
    "tools_catalog",
    "validate_brace_syntax",
    "validate_prompt_syntax",
]
