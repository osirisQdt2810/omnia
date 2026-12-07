"""The agent's tools that read Omnia's own knowledge: its guides and its code (ADR-070).

* :mod:`.search_guides` — :class:`SearchGuidesTool`, the guides' sections;
* :mod:`.search_code` — :class:`SearchCodeTool`, the code's pieces (ADR-069's index).

Pure: no ``aqt``/``anki``.
"""

from __future__ import annotations

from omnia.core.intelligence.assistant.tools.knowledge.search_code import SearchCodeTool
from omnia.core.intelligence.assistant.tools.knowledge.search_guides import (
    SearchGuidesTool,
)

__all__ = ["SearchCodeTool", "SearchGuidesTool"]
