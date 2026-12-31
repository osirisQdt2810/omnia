"""Translation provider interface.

Pure module — no Anki imports. A translation service is built by its ``@register_translator``
registration (:mod:`omnia.core.intelligence.providers.translate.registry`); a language model is
wrapped by :class:`~omnia.core.intelligence.providers.translate.language_model.LanguageModelTranslator`.
"""

from __future__ import annotations

from abc import abstractmethod
from dataclasses import dataclass

from omnia.core.intelligence.providers.base import ProviderBase


@dataclass(frozen=True)
class Translation:
    """A text in another language, its line breaks kept."""

    text: str
    #: The English name of the language it was translated from; ``""`` when that is not known.
    source: str = ""


class TranslationProvider(ProviderBase):
    """Translates a text into one language.

    Adding a service means subclassing this and registering it with ``@register_translator`` — no
    feature code changes (ADR-004). ``name`` / ``requires_api`` / ``from_config`` come from
    :class:`~omnia.core.intelligence.providers.base.ProviderBase`.
    """

    # The model that answers, ``""`` for a service with only one: part of what a remembered
    # translation is filed under.
    model: str = ""

    @abstractmethod
    def translate(
        self, text: str, target: str, source: str = "", *, instructions: str = ""
    ) -> Translation:
        """Return ``text`` in ``target``.

        Args:
            text: What to translate, exactly as it was selected.
            target: The language to translate into, by its English name ("Vietnamese").
            source: The language ``text`` is in, by its English name; ``""``: work it out.
            instructions: The learner's own wishes ("use southern Vietnamese words"). A
                provider that takes none ignores them.

        Raises:
            ProviderError: On bad config, an HTTP/network failure, or an empty answer.
        """
