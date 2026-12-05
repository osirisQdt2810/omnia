"""The provider hub: builds the configured LLM/TTS/STT providers from config, and caches them.

Re-exported by :mod:`omnia.core.providers`, which is where callers import them from.

- ``hub``: :class:`ProviderHub`, handed to plugins (a per-plugin view each) to build providers.
- ``provider_configs``: :class:`ProviderConfigs`, the settings a hub reads and the flat config
  each provider kind is built from.
- ``cache``: :class:`ProviderCache`, what the hub and every view of it have built.
- ``auto_voice``: :class:`AutoVoiceMap` and :func:`split_provider_voice`, the Auto-detect voice
  of each language.
"""

from __future__ import annotations

from omnia.core.providers.hub.auto_voice import AutoVoiceMap, split_provider_voice
from omnia.core.providers.hub.cache import ProviderCache
from omnia.core.providers.hub.hub import ProviderHub
from omnia.core.providers.hub.provider_configs import ProviderConfigs

__all__ = [
    "AutoVoiceMap",
    "ProviderCache",
    "ProviderConfigs",
    "ProviderHub",
    "split_provider_voice",
]
