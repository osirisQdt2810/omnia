"""Translation provider package: the interface, its registry, and the language-model one.

A kind of its own beside LLM, TTS and STT (ADR-176): models made only for translation exist, and
so do services that are no language model at all. ``provider`` is the interface, ``registry`` the
services by id (none yet: a new one is one subclass and one ``@register_translator``),
``source_language`` which language a text is in, cheaply. ``language_model`` translates with any
:class:`~omnia.core.intelligence.providers.llm.LLMProvider`; the hub wraps one whenever the chosen
provider is not in the registry. Pure module — no Anki imports.
"""

from __future__ import annotations

from omnia.core.intelligence.providers.translate.language_model import (
    LanguageModelTranslator,
)
from omnia.core.intelligence.providers.translate.provider import (
    Translation,
    TranslationProvider,
)
from omnia.core.intelligence.providers.translate.registry import (
    TRANSLATION_REGISTRY,
    available_translators,
    create_translator,
    register_translator,
)
from omnia.core.intelligence.providers.translate.source_language import SourceLanguage

__all__ = [
    "TRANSLATION_REGISTRY",
    "LanguageModelTranslator",
    "SourceLanguage",
    "Translation",
    "TranslationProvider",
    "available_translators",
    "create_translator",
    "register_translator",
]
