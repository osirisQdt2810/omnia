"""What a sample presets in the features that read settings per note type or card (ADR-129), and the
quick asks it ships (ADR-146).

- ``keys``: :data:`PRESET_KEYS`, per feature the settings a sample may preset, and
  :data:`FIELD_KEYS`, the ones that name fields of its note type (restated, pinned by tests).
- ``scoped``: :class:`FeaturePresets`, the manifest's ``settings`` read and checked, one
  :class:`ScopedPreset` per feature: values per card or for the note type, and the scopes
  switched off.
- ``quick_asks``: :class:`SampleQuickAsks`, the questions about its cards a sample adds to the
  Assistant's panel.

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

from omnia.plugins.samples.library.catalog.presets.keys import (
    FIELD_KEYS,
    PRESET_KEYS,
)
from omnia.plugins.samples.library.catalog.presets.quick_asks import SampleQuickAsks
from omnia.plugins.samples.library.catalog.presets.scoped import (
    ALL_CARDS,
    NOTE_TYPE,
    FeaturePresets,
    ScopedPreset,
)

__all__ = [
    "ALL_CARDS",
    "FIELD_KEYS",
    "NOTE_TYPE",
    "PRESET_KEYS",
    "FeaturePresets",
    "SampleQuickAsks",
    "ScopedPreset",
]
