"""Google Translate"s keyless voice, one per language (gTTS-style).

One implementation of :class:`~omnia.core.intelligence.providers.tts.contract.TTSProvider`:
``api`` holds it; importing the package registers it.
"""

from __future__ import annotations

from omnia.core.intelligence.providers.tts.google_translate.api import (
    GoogleTranslateTTS,
)

__all__ = ["GoogleTranslateTTS"]
