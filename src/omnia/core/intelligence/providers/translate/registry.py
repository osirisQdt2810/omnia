"""The translation binding of the generic provider registry (ADR-014).

Symmetric with the LLM, TTS and STT bindings: one :class:`ProviderRegistry` instance, and the thin
``register_translator`` / ``create_translator`` / ``available_translators`` functions over it. Only
services that are no language model register here, each under a name no LLM provider has: any
other name is a language model's, which the hub wraps.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import TYPE_CHECKING, Any, Optional

from omnia.core.intelligence.providers.registry import ProviderRegistry
from omnia.core.intelligence.providers.translate.provider import TranslationProvider

if TYPE_CHECKING:
    from omnia.core.system.network.transport import HttpClient

# name -> provider class. Empty today, and no default: with no choice made, Omnia's default text
# model translates.
TRANSLATION_REGISTRY: ProviderRegistry[TranslationProvider] = ProviderRegistry(
    "Translation", default=""
)


def register_translator(
    *names: str,
) -> Callable[[type[TranslationProvider]], type[TranslationProvider]]:
    """Register a :class:`TranslationProvider` subclass under one or more config names.

    Raises:
        ValueError: If ``names`` is empty, any name is empty, or a name is already bound to a
            DIFFERENT class.
    """
    return TRANSLATION_REGISTRY.register(*names)


def create_translator(
    config: dict[str, Any], http: Optional[HttpClient] = None
) -> TranslationProvider:
    """Instantiate the translation service named by ``config['provider']``.

    Raises:
        ProviderError: If the provider name is unknown.
    """
    return TRANSLATION_REGISTRY.create(config, http)


def available_translators() -> list[str]:
    """Return the registered translation service names, sorted."""
    return TRANSLATION_REGISTRY.names()
