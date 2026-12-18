"""Solo: one field, one round trip, the pre-batching behaviour (pure).

:class:`SoloPlanner` (``planner``) plans one :class:`SoloTask` per field; ``SOLO_PLANNER`` is the
shared instance ``OMNIA_SMART_NOTES_BATCHING = -1`` restores.

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

from omnia.plugins.intelligence.smart_notes.engine.batching.solo.planner import (
    SOLO_PLANNER,
    SoloPlanner,
    SoloTask,
)

__all__ = ["SOLO_PLANNER", "SoloPlanner", "SoloTask"]
