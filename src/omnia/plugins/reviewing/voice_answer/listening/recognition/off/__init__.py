"""Bias recognition Off: the speech model is told nothing (pure).

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

from omnia.plugins.reviewing.voice_answer.listening.recognition.off.plain import NoHint

__all__ = ["NoHint"]
