"""The STT binding of the generic provider registry (ADR-014).

Symmetric with the LLM and TTS bindings: one :class:`ProviderRegistry` instance, and the thin
``register_stt`` / ``create_stt_provider`` / ``available_*`` functions over it. Each provider
registers itself at import, so ``stt/__init__.py`` must import every provider module.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import TYPE_CHECKING, Any, Optional

from omnia.core.intelligence.providers.registry import ProviderRegistry
from omnia.core.intelligence.providers.stt.contract import STTProvider

if TYPE_CHECKING:
    from omnia.core.system.network.transport import HttpClient

# name -> provider class; the openai family shares one class across several names. No default
# (D5): speech recognition starts unset, and a config that names no provider is said to be one
# the registry does not know rather than run on a provider the learner never chose.
STT_REGISTRY: ProviderRegistry[STTProvider] = ProviderRegistry("STT", default="")


def register_stt(
    *names: str,
) -> Callable[[type[STTProvider]], type[STTProvider]]:
    """Register an :class:`STTProvider` subclass under one or more config names.

    Raises:
        ValueError: If ``names`` is empty, any name is empty, or a name is already bound to a
            DIFFERENT class.
    """
    return STT_REGISTRY.register(*names)


def create_stt_provider(
    config: dict[str, Any], http: Optional[HttpClient] = None
) -> STTProvider:
    """Instantiate the STT provider named by ``config['provider']``.

    Raises:
        ProviderError: If the provider name is unknown.
    """
    return STT_REGISTRY.create(config, http)


def available_stt_providers() -> list[str]:
    """Return the registered STT provider names, sorted."""
    return STT_REGISTRY.names()


def available_stt_providers_requiring_api() -> list[str]:
    """STT providers that need an API key (skippable in real-provider tests)."""
    return STT_REGISTRY.requiring_api()


def available_keyless_stt_providers() -> list[str]:
    """STT providers callable WITHOUT a key (the local engine)."""
    return STT_REGISTRY.keyless()
