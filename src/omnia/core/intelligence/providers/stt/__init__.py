"""Speech-to-text provider package — interface, registry, and the concrete providers.

Importing it registers every provider (the ``@register_stt`` decorators run at import). Every
provider is reached over the network (ADR-071): the local ``faster_whisper`` engine moved into
omnia-infer (§5.1), reached like any other endpoint. Pure module — no Anki imports.
"""

from __future__ import annotations

# Imported for their registration side effect: the registry is empty until this runs.
from omnia.core.intelligence.providers.stt import openai_compatible
from omnia.core.intelligence.providers.stt.base import STTProvider, Transcript
from omnia.core.intelligence.providers.stt.openai_compatible import CLOUD_STT_MODELS
from omnia.core.intelligence.providers.stt.phonemes import PhonemeModels
from omnia.core.intelligence.providers.stt.registry import (
    STT_REGISTRY,
    available_keyless_stt_providers,
    available_stt_providers,
    available_stt_providers_requiring_api,
    create_stt_provider,
)

__all__ = [
    "CLOUD_STT_MODELS",
    "STT_REGISTRY",
    "PhonemeModels",
    "STTProvider",
    "Transcript",
    "available_keyless_stt_providers",
    "available_stt_providers",
    "available_stt_providers_requiring_api",
    "create_stt_provider",
]
