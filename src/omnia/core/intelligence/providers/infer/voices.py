"""``InferVoiceCatalog``: one endpoint's TTS voices, for pickers and the Auto-detect map.

A model's voices are asked for once per (endpoint, model) and kept — a picker's submenu opening
twice in one session, or the Auto-detect map and a feature's own voice picker both reading the
same endpoint's model, costs one request. :meth:`forget` clears it (a saved key, a new model
picked on the card): the next ask ``refresh``es.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, Optional

from omnia.core.intelligence.providers.infer.client_factory import InferClientFactory
from omnia.core.intelligence.providers.infer.tts import InferTTSProvider

if TYPE_CHECKING:
    from omnia.core.intelligence.providers.tts.base import TTSVoice


class InferVoiceCatalog:
    """Voices of an endpoint's TTS models, cached per ``(base_url, model)``.

    Args:
        factory: Builds the endpoint's clients (DIP; tests inject a fake one).
    """

    def __init__(self, factory: Optional[InferClientFactory] = None) -> None:
        self._factory = factory or InferClientFactory()
        self._cache: dict[tuple[str, str], list[TTSVoice]] = {}

    def voices(
        self, config: Mapping[str, Any], model: str, *, refresh: bool = False
    ) -> list[TTSVoice]:
        """``model``'s voices on the endpoint ``config`` names, fetched once and kept.

        Returns:
            The endpoint's own list, or OpenAI's curated seed for a non-omnia-infer endpoint
            that has not answered yet (:meth:`InferTTSProvider.voices`'s empty-list fallback,
            widened here so a picker still has something to offer).
        """
        from omnia.core.intelligence.providers.tts.vendors.openai_compatible import (
            OpenAICompatibleTTS,
        )

        key = (str(config.get("base_url", "") or ""), model)
        if refresh:
            self._cache.pop(key, None)
        if key not in self._cache:
            provider = InferTTSProvider({**config, "model": model}, self._factory)
            found = provider.voices()
            if not found:
                # An empty answer reads identically whether the model genuinely has none or
                # the endpoint was briefly unreachable/busy (`InferTTSProvider.voices`'s own
                # empty-list fallback does not distinguish them). Hand back the curated seed
                # without pinning it, so the next ask tries the endpoint again rather than
                # being stuck on the seed until an explicit :meth:`forget`.
                return list(OpenAICompatibleTTS.CURATED_VOICES)
            self._cache[key] = found
        # A copy: a caller that sorts or trims its list never changes the one kept here.
        return list(self._cache[key])

    def endpoint_voices(
        self, provider: str, config: Mapping[str, Any]
    ) -> list[TTSVoice]:
        """The voices endpoint ``provider`` speaks with: those of the Sound model picked on its
        card (``config["model"]``), each under the endpoint's own id, so a picker stores
        ``"custom:<label>:<voice>"`` like any provider's. Asked anew (a Refresh); none for a
        card with no Sound model, or an endpoint that does not answer.
        """
        from dataclasses import replace

        model = str(config.get("model", "") or "")
        if not model:
            return []
        found = InferTTSProvider(dict(config), self._factory).voices()
        if found:
            # An empty answer is never pinned (:meth:`voices`'s own rule): it reads
            # identically whether the model has no voices or the endpoint was briefly
            # unreachable, so caching it would survive a Refresh until an explicit forget().
            self._cache[(str(config.get("base_url", "") or ""), model)] = found
        return [replace(voice, provider=provider) for voice in found]

    def forget(self, config: Optional[Mapping[str, Any]] = None) -> None:
        """Drop the cache: every endpoint's (``config`` omitted), or just one's.

        Called after a card's key or model changes, so the next ask ``refresh``es rather than
        serving a now-stale list — the same rule the reviewing pane's ``omniaForgetModelLists``
        follows on the JS side.
        """
        if config is None:
            self._cache.clear()
            return
        base_url = str(config.get("base_url", "") or "")
        for key in [k for k in self._cache if k[0] == base_url]:
            del self._cache[key]
