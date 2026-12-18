"""The room's noise floor through one listen: measured, then followed (pure).

The third stage of a listen, after the frame features: :class:`NoiseFloorTracker` holds the
level of the room that speech has to rise above. Standard (the default) freezes it once speech
may have started; Robust keeps learning it from the frames that are not voice.

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

from omnia.core.intelligence.speech.listening.noise.floor import (
    FLOOR_MAX_DB,
    FLOOR_MIN_DB,
    NoiseFloorTracker,
)

__all__ = ["FLOOR_MAX_DB", "FLOOR_MIN_DB", "NoiseFloorTracker"]
