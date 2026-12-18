"""The Assistant agent's tools: read-only lookups whose results are cited sources (ADR-070).

* :mod:`.toolbox` — :class:`AssistantToolbox`, the tools a question may call;
* :mod:`.contract` — :class:`AssistantTool`, their shared shape (results as sources);
* :mod:`.observation_screen` — :class:`ObservationScreen`, a result's instruction-like lines
  withheld;
* :mod:`.knowledge` — the guides and the code;
* :mod:`.collection` — the learner's decks, templates and notes.

Pure: no ``aqt``/``anki`` at import.
"""

from __future__ import annotations

from omnia.core.intelligence.assistant.tools.contract import AssistantTool
from omnia.core.intelligence.assistant.tools.observation_screen import ObservationScreen
from omnia.core.intelligence.assistant.tools.toolbox import (
    CARDS,
    DECKS,
    NONE,
    AssistantToolbox,
)

__all__ = [
    "CARDS",
    "DECKS",
    "NONE",
    "AssistantTool",
    "AssistantToolbox",
    "ObservationScreen",
]
