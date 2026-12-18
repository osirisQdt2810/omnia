"""Standard noise handling, the default: the energy detector (pure).

:class:`EnergyGate` takes a frame for voice when it is loud enough over the room's floor, the
learner's Sensitivity setting choosing the margin.

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

from omnia.core.intelligence.speech.listening.activity.standard.energy_gate import (
    EnergyGate,
)

__all__ = ["EnergyGate"]
