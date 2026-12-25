"""Speech-to-text provider package — interface, registry, and one subpackage per provider.

Importing it registers every provider (the ``@register_stt`` decorators run at import). Every
provider is reached over the network (ADR-071): the local ``faster_whisper`` engine moved into
omnia-infer (§5.1), reached like any other endpoint. ``streaming`` holds the live shape
(:class:`StreamingSTTProvider`, ADR-120): one utterance fed while it is spoken, its words back
as they are heard; omnia-infer's implementation is ``providers/infer/streaming``.
``provider`` is the interface, ``registry`` the providers by id, ``phonemes`` which models hear
sounds rather than words. ``voice_activity`` is what knows no words (:class:`SpeechDetector`, ADR-149): whether a live
recording is speech; omnia-infer's is ``providers/infer/voice_activity``. Pure module — no Anki
imports.
"""

from __future__ import annotations

# Imported for its registration side effect: the registry is empty until this runs.
from omnia.core.intelligence.providers.stt.openai_compatible import CLOUD_STT_MODELS
from omnia.core.intelligence.providers.stt.phonemes import PhonemeModels
from omnia.core.intelligence.providers.stt.provider import STTProvider, Transcript
from omnia.core.intelligence.providers.stt.registry import (
    STT_REGISTRY,
    available_keyless_stt_providers,
    available_stt_providers,
    available_stt_providers_requiring_api,
    create_stt_provider,
)
from omnia.core.intelligence.providers.stt.streaming import (
    StreamingSTTProvider,
    StreamListener,
)
from omnia.core.intelligence.providers.stt.voice_activity import (
    SpeechDetector,
    SpeechTrack,
)

__all__ = [
    "CLOUD_STT_MODELS",
    "STT_REGISTRY",
    "PhonemeModels",
    "STTProvider",
    "SpeechDetector",
    "SpeechTrack",
    "StreamListener",
    "StreamingSTTProvider",
    "Transcript",
    "available_keyless_stt_providers",
    "available_stt_providers",
    "available_stt_providers_requiring_api",
    "create_stt_provider",
]
