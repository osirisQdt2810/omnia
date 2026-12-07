"""The language a field is in, and the voice it is read in (pure; no ``aqt``/``anki``).

* :mod:`.language` — :class:`LanguageDetector`, the language of a text, for picking a voice;
* :mod:`.voice_pick` — :class:`RandomVoiceResolver`, the voice a "random" voice setting resolves
  to, seeded so a note keeps its voice.
"""

from __future__ import annotations

from omnia.plugins.intelligence.smart_notes.engine.voice.language import (
    LanguageDetector,
    LanguageGuess,
    detect_language,
)
from omnia.plugins.intelligence.smart_notes.engine.voice.voice_pick import (
    RandomVoice,
    RandomVoiceResolver,
    random_voice_catalog,
)

__all__ = [
    "LanguageDetector",
    "LanguageGuess",
    "RandomVoice",
    "RandomVoiceResolver",
    "detect_language",
    "random_voice_catalog",
]
