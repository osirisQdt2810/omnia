"""The OpenAI-family speech endpoints (OpenAI, OpenRouter, a server of your own).

One implementation of :class:`~omnia.core.intelligence.providers.tts.contract.TTSProvider`:
``api`` holds it; importing the package registers it.
"""

from __future__ import annotations

from omnia.core.intelligence.providers.tts.openai_compatible.api import (
    OpenAICompatibleTTS,
)

__all__ = ["OpenAICompatibleTTS"]
