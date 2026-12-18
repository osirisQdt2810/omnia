"""The Pronunciation check's modes: how a take is listened to (ADR-101).

Pure: no ``aqt``/``anki``. Importing the package registers every mode; each mode is one
subpackage.

Modules:

- ``contract``: :class:`PronunciationMode` (the ABC), :class:`CheckModels`.
- ``registry``: :class:`PronunciationModeRegistry`, ``MODES``, ``register_mode``,
  ``DEFAULT_MODE``.
- ``words``: :class:`WordsMode`: the words heard.
- ``sounds``: :class:`SoundsMode`: the words, and the sounds a phoneme model heard.
"""

from __future__ import annotations

from omnia.core.intelligence.speech.pronunciation.modes.contract import (
    CheckModels,
    PronunciationMode,
)
from omnia.core.intelligence.speech.pronunciation.modes.registry import (
    DEFAULT_MODE,
    MODES,
    PronunciationModeRegistry,
    register_mode,
)
from omnia.core.intelligence.speech.pronunciation.modes.sounds import SoundsMode
from omnia.core.intelligence.speech.pronunciation.modes.words import WordsMode

__all__ = [
    "DEFAULT_MODE",
    "MODES",
    "CheckModels",
    "PronunciationMode",
    "PronunciationModeRegistry",
    "SoundsMode",
    "WordsMode",
    "register_mode",
]
