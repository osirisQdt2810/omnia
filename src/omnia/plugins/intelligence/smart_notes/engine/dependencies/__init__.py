"""How a note type's smart fields depend on each other (pure; no ``aqt``/``anki``).

* :mod:`.graph` — :class:`FieldGraph`, the fields and the edges between them, laid out for the
  Studio's graph;
* :mod:`.consistency` — whether the prompts and the declared dependencies agree;
* :mod:`.ordering` — the order (and the levels) fields generate in, and the cycle that refuses
  one;
* :mod:`.staleness` — :class:`FieldEdit`, which fields a hand edit made stale.
"""

from __future__ import annotations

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
from omnia.plugins.intelligence.smart_notes.engine.dependencies.staleness import (
    FieldEdit,
)

__all__ = [
    "ConsistencyResult",
    "FieldEdit",
    "FieldGraph",
    "FieldNode",
    "GraphEdge",
    "NodeEdgeSet",
    "SmartNotesCycleError",
    "order_rule_levels",
    "order_rules",
    "validate_prompt_syntax",
]
