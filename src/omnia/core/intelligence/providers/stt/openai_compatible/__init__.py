"""OpenAI-compatible speech-to-text (OpenAI, Groq, or any compatible endpoint).

One implementation of :class:`~omnia.core.intelligence.providers.stt.contract.STTProvider`:
``api`` holds it and the cloud models each name offers; importing the package registers it.
"""

from __future__ import annotations

from omnia.core.intelligence.providers.stt.openai_compatible.api import (
    CLOUD_STT_MODELS,
    OpenAICompatibleSTT,
)

__all__ = ["CLOUD_STT_MODELS", "OpenAICompatibleSTT"]
