"""Provider layer: LLM + TTS + STT abstractions and a small hub that builds them from config.

Features depend on the :class:`~omnia.core.providers.llm.LLMProvider` /
:class:`~omnia.core.providers.tts.TTSProvider` / :class:`~omnia.core.providers.stt.STTProvider`
interfaces, never on a concrete SDK (ADR-004). The :class:`ProviderHub` is handed to plugins via
the ``PluginContext``.

* :mod:`.hub` — the :class:`ProviderHub` that builds the configured providers, and its cache;
* :mod:`.base`, :mod:`.registry`, :mod:`.errors` — what every provider kind shares (ADR-014);
* :mod:`.llm`, :mod:`.tts`, :mod:`.stt` — one package per provider kind;
* :mod:`.views` — the provider data shaped for the settings pages (the catalog, the accounts);
* :mod:`.endpoints` — talking to an endpoint: the OpenAI-family base URLs, a self-hosted
  server's remote control, and the Vertex token sources;
* :mod:`.usage`, :mod:`.embedding` — the usage stores, recorders and recording wrappers, and the
  embedder interface;
* :mod:`.presets` — the AI presets: the kinds of AI work a feature declares, Omnia's own AI
  consumers, and the model choices stored per feature (ADR-034, ADR-048).

Modules:

- ``base``: Kind-agnostic provider interface — what an LLM, a TTS engine (and a future kind)
  share.
- ``embedding``: Sentence vectors: the one interface a feature needs to compare texts by
  meaning.
- ``errors``: Provider error type.
- ``hub``: The provider hub: builds the configured LLM/TTS/STT providers from config, and caches
  them.
- ``presets``: Per-feature AI presets: which provider and model one feature uses for one kind of
  AI work.
- ``registry``: One generic provider registry, bound once per provider kind (ADR-014).
"""

from __future__ import annotations

from omnia.core.providers.errors import ProviderError
from omnia.core.providers.hub import ProviderCache, ProviderHub, split_provider_voice
from omnia.core.providers.llm import (
    LLMProvider,
    available_keyless_llm_providers,
    available_llm_providers,
    available_llm_providers_requiring_api,
    create_llm_provider,
)
from omnia.core.providers.stt import STTProvider
from omnia.core.providers.tts import (
    TTSProvider,
    available_keyless_tts_providers,
    available_tts_providers,
    available_tts_providers_requiring_api,
    create_tts_provider,
)

__all__ = [
    "LLMProvider",
    "ProviderCache",
    "ProviderError",
    "ProviderHub",
    "STTProvider",
    "TTSProvider",
    "available_keyless_llm_providers",
    "available_keyless_tts_providers",
    "available_llm_providers",
    "available_llm_providers_requiring_api",
    "available_tts_providers",
    "available_tts_providers_requiring_api",
    "create_llm_provider",
    "create_tts_provider",
    "split_provider_voice",
]
