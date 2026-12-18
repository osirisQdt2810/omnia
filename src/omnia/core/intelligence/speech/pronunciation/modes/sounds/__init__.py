"""Sounds mode: the words, and the sounds a phoneme model heard (ADR-101).

:class:`SoundsMode` (``hearing``) hears the take as Words mode does, then by the chosen sounds
model.

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

from omnia.core.intelligence.speech.pronunciation.modes.sounds.hearing import (
    NO_SOUNDS_MODEL,
    SoundsMode,
)

__all__ = ["NO_SOUNDS_MODEL", "SoundsMode"]
