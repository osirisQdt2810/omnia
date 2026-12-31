"""Which shipped providers a picker offers: the ones that can be used from here (pure).

A provider is offered when the learner can make it work without leaving Omnia: it needs no key
(the local engines, edge_tts, google_translate), 🔑 Keys has a card that sets it up (Gemini,
Vertex, OpenRouter — and google_cloud, which signs in with the Vertex card's service account),
it is already set up (a key written into the settings file by hand), or it is one of the
learner's own endpoints. Anything else — the bare ``openai`` and ``openai_compatible`` names, for
which no card exists — is a dead end: choosing it fails with "requires an api_key" and nothing
on screen says where a key would go. So it is not offered.

Display only (ADR-010): a choice already stored on a provider this hides stays as it is in the
settings; the picker, which never offers it, reads it as Omnia's default. What a posted choice is
checked against is still the whole registry.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import TYPE_CHECKING, Any, Optional

if TYPE_CHECKING:
    from omnia.core.components.config.models import (
        LLMSettings,
        STTSettings,
        TTSSettings,
    )

#: The shipped TTS providers that sign in with a 🔑 Keys card of another kind: google_cloud
#: uses the Vertex card's service account (``ProviderConfigs.vertex_auth``).
_SET_UP_BY_CARD: Mapping[str, str] = {"google_cloud": "gemini_vertex"}


class ProviderOffer:
    """Decides, per kind of AI work, which provider names a picker lists.

    Args:
        llm: The LLM settings (where the endpoints and the shipped LLM keys live).
        tts: The TTS settings; None offers every TTS provider.
        stt: The speech-to-text settings; None offers every speech provider.
    """

    def __init__(
        self,
        llm: LLMSettings,
        tts: Optional[TTSSettings] = None,
        stt: Optional[STTSettings] = None,
    ) -> None:
        self._llm = llm
        self._tts = tts
        self._stt = stt

    def offers(self, kind: str, name: str, cls: Any = None) -> bool:
        """Whether a ``kind`` picker (``text``, ``image``, ``tts``/``sound``, ``stt``,
        ``translate``) lists ``name``.

        ``cls`` is the provider's registered class, when the caller has it: one that needs no
        key is always offered.
        """
        from omnia.core.components.config.models import (
            LEGACY_ENDPOINT_PROVIDER,
            custom_provider_label,
        )
        from omnia.core.intelligence.providers.translate import TRANSLATION_REGISTRY

        if custom_provider_label(name):
            return True
        if cls is not None and not getattr(cls, "requires_api", True):
            return True
        if kind == "translate" and name in TRANSLATION_REGISTRY:
            return True  # a translation service, not a language model (ADR-176)
        if kind in ("text", "image", "translate"):
            if name == LEGACY_ENDPOINT_PROVIDER:
                return (
                    False  # retired: a server of your own is a named endpoint (ADR-022)
                )
            return name in _key_card_ids() or self._llm.is_set_up(name)
        if kind in ("tts", "sound"):
            if name in _SET_UP_BY_CARD:
                return True
            return self._sub_is_set_up(self._tts, name)
        if kind == "stt":
            return self._sub_is_set_up(self._stt, name)
        return True

    def names(self, kind: str, names: Iterable[str]) -> list[str]:
        """``names`` with only the offered ones kept, in their order."""
        return [name for name in names if self.offers(kind, name)]

    def registry(self, kind: str, registry: Mapping[str, Any]) -> dict[str, Any]:
        """``registry`` with only the offered providers kept."""
        return {
            name: cls for name, cls in registry.items() if self.offers(kind, name, cls)
        }

    @staticmethod
    def _sub_is_set_up(settings: Any, name: str) -> bool:
        """A kind's ``[<kind>.<name>]`` has its key (no settings at all: offered, as before)."""
        if settings is None:
            return True
        sub = getattr(settings, name, None)
        check = getattr(sub, "is_set_up", None)
        return bool(sub is not None and (check is None or check()))


def _key_card_ids() -> frozenset[str]:
    """The shipped LLM providers 🔑 Keys has a card for."""
    from omnia.core.intelligence.providers.hub.views.accounts import KEY_CARD_SPECS

    return frozenset(str(spec["id"]) for spec in KEY_CARD_SPECS)
