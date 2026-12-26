"""TTS provider package — interface, registry, and the aggregated voice catalog.

This package is the SINGLE source of TTS voice data: each provider declares its own curated
voices on its class (:attr:`TTSProvider.CURATED_VOICES`) and exposes them polymorphically via
:meth:`TTSProvider.list_voices`. :func:`voices_for` / :func:`refresh_voices` aggregate across
providers so the settings catalog/GUI never import a concrete provider. Pure module — no Anki
imports; never imports ``omnia.core.intelligence.providers.hub.views.catalog`` (the dependency runs the other
way).

* :mod:`.provider`, :mod:`.registry` — the interface every engine implements, and its registry;
* :mod:`.voices` — the languages, the engines offered, and their voices aggregated;
* :mod:`.speed`, :mod:`.voice_cache` — the speaking rate, and the cache of fetched voice lists;
* one subpackage per engine, each synthesizing on another machine's server: :mod:`.edge`
  (Microsoft Edge's read-aloud voices, keyless, over a websocket), :mod:`.google_translate`
  (Google Translate's keyless voice), :mod:`.google_cloud` (Google Cloud Text-to-Speech, with a
  service account) and :mod:`.openai_compatible` (OpenAI, OpenRouter, a server of your own). An
  omnia-infer-compatible endpoint (``infer``, ADR-071) is
  :mod:`omnia.core.intelligence.providers.infer.tts` — every model that used to run on THIS computer
  (Kokoro, Piper, VietTTS) moved into omnia-infer (§5.1).

Modules:

- ``provider``: TTS provider interface.
- ``registry``: The TTS binding of the generic provider registry.
- ``speed``: How fast the generated voice speaks, and what each engine calls that.
- ``voice_cache``: Cache of fetched TTS voices (the Refresh result), behind a swappable backend.
- ``voices``: The TTS voice catalog: the languages, the engines offered, and every engine's
  voices.
"""

from __future__ import annotations

# Import every provider module so its ``@register_tts`` runs at package import (mirrors how
# ``plugins/__init__.py`` imports each feature). The registry is empty until these run.
# The order IS the registration order, which the voice pickers list engines in, so isort must
# not sort it by subpackage: add a new engine at its place here.
# isort: off
from omnia.core.intelligence.providers.tts import edge as edge_tts
from omnia.core.intelligence.providers.tts import google_cloud
from omnia.core.intelligence.providers.tts import google_translate
from omnia.core.intelligence.providers.tts import openai_compatible
from omnia.core.intelligence.providers.infer import tts as infer_tts

# isort: on
from omnia.core.intelligence.providers.tts.provider import TTSProvider, TTSVoice
from omnia.core.intelligence.providers.tts.registry import (
    TTS_REGISTRY,
    available_keyless_tts_providers,
    available_tts_providers,
    available_tts_providers_requiring_api,
    create_tts_provider,
)
from omnia.core.intelligence.providers.tts.voices import (
    LANGUAGES,
    TTS_PROVIDERS,
    aggregated_voices,
    offered_voices,
    refresh_voices,
    tts_models,
    voices_for,
)

__all__ = [
    "LANGUAGES",
    "TTS_PROVIDERS",
    "TTSProvider",
    "TTSVoice",
    "aggregated_voices",
    "available_keyless_tts_providers",
    "available_tts_providers",
    "available_tts_providers_requiring_api",
    "create_tts_provider",
    "offered_voices",
    "refresh_voices",
    "tts_models",
    "voices_for",
]
