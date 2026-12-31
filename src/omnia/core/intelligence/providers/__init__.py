"""Provider layer: LLM, TTS, STT and translation, and a small hub that builds them from config.

Features depend on the :class:`~omnia.core.intelligence.providers.llm.LLMProvider` /
:class:`~omnia.core.intelligence.providers.tts.TTSProvider` / :class:`~omnia.core.intelligence.providers.stt.STTProvider`
interfaces, never on a concrete SDK (ADR-004). The :class:`ProviderHub` is handed to plugins via
the ``PluginContext``.

* :mod:`.hub` — the :class:`ProviderHub` that builds the configured providers, and its cache;
  the usage stores and recorders (``hub.usage``); the provider data shaped for the settings
  pages (``hub.views``: the catalog, the accounts);
* :mod:`.base`, :mod:`.registry`, :mod:`.errors` — what every provider kind shares (ADR-014);
* :mod:`.llm`, :mod:`.tts`, :mod:`.stt`, :mod:`.translate` — one package per provider kind;
  :mod:`.infer` — the omnia-infer client every kind of it talks through;
* :mod:`.endpoints` — talking to an endpoint: its model list, its mode, a local runtime woken
  before each call;
* :mod:`.openai_family`, :mod:`.token_source` — the OpenAI-family base URLs, and the Vertex
  token sources, shared by every vendor that needs them;
* :mod:`.presets` — the AI presets: the kinds of AI work a feature declares, Omnia's own AI
  consumers, and the model choices stored per feature (ADR-034, ADR-048).

Modules:

- ``base``: Kind-agnostic provider interface — what an LLM, a TTS engine (and a future kind)
  share — and the ``Embedder`` interface (sentence embedding).
- ``errors``: Provider error type.
- ``openai_family``: Base URLs for the OpenAI-compatible family — one table, shared by every
  provider kind.
- ``presets``: Per-feature AI presets: which provider and model one feature uses for one kind of
  AI work.
- ``registry``: One generic provider registry, bound once per provider kind (ADR-014).
- ``token_source``: Vertex AI access-token acquisition — a Strategy pattern.
"""

from __future__ import annotations

from omnia.core.intelligence.providers.errors import ProviderError
from omnia.core.intelligence.providers.hub import (
    ProviderCache,
    ProviderHub,
    split_provider_voice,
)
from omnia.core.intelligence.providers.llm import (
    LLMProvider,
    available_keyless_llm_providers,
    available_llm_providers,
    available_llm_providers_requiring_api,
    create_llm_provider,
)
from omnia.core.intelligence.providers.stt import STTProvider
from omnia.core.intelligence.providers.translate import TranslationProvider
from omnia.core.intelligence.providers.tts import (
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
    "TranslationProvider",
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
