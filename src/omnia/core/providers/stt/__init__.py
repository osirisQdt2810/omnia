"""Speech-to-text provider package — interface, registry, and the concrete providers.

Importing it registers every provider (the ``@register_stt`` decorators run at import) and the
``speech`` native runtime. Pure module — no Anki imports.
"""

from __future__ import annotations

# Imported for their registration side effect: the registry is empty until these run.
from omnia.core.providers.stt import faster_whisper, openai_compatible
from omnia.core.providers.stt.base import STTProvider, Transcript
from omnia.core.providers.stt.faster_whisper import (
    LOCAL_STT_MODELS,
    LOCAL_STT_PROVIDER,
)
from omnia.core.providers.stt.openai_compatible import CLOUD_STT_MODELS
from omnia.core.providers.stt.registry import (
    STT_REGISTRY,
    available_keyless_stt_providers,
    available_stt_providers,
    available_stt_providers_requiring_api,
    create_stt_provider,
)

__all__ = [
    "CLOUD_STT_MODELS",
    "LOCAL_STT_MODELS",
    "LOCAL_STT_PROVIDER",
    "STT_REGISTRY",
    "STTProvider",
    "Transcript",
    "available_keyless_stt_providers",
    "available_stt_providers",
    "available_stt_providers_requiring_api",
    "create_stt_provider",
]
