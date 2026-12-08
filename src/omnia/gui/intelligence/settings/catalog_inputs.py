"""What a live settings context contributes to the provider catalog.

The catalog itself (:mod:`omnia.core.intelligence.providers.hub.views.catalog`) is a pure module: it knows the
shipped providers and their curated model ids, and takes everything user-specific as arguments.
This is the other half — reading those arguments off a context — and it lives here, in one
place, because three readers need it and they must not disagree: the AI settings window bakes
it, the Smart Notes dialog bakes it, and adding or removing an endpoint rebuilds it.
The windows bake the catalog once, when they open. The AI settings window then lets the user
add and remove their own endpoints, and save a card's key and models, while it is open, so it
has to rebuild the same thing from the same reader; a second derivation of "which providers
exist" is how a removed endpoint stayed on offer in one picker after it had gone from another,
and how an endpoint added in 🔑 Keys was missing from Speech recognition until the window was
opened again.

Which SHIPPED providers are listed is :class:`~omnia.core.intelligence.providers.hub.views.ProviderOffer`'s: the
ones that can be set up from 🔑 Keys, or are set up already.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Optional, cast

from omnia.core.components.logs import get_logger
from omnia.core.intelligence.providers.hub.views import ProviderOffer
from omnia.core.intelligence.providers.hub.views.catalog import catalog_payload
from omnia.core.intelligence.providers.llm import LLM_PROVIDERS

logger = get_logger(__name__)


class CatalogInputs:
    """The user-specific half of the catalog: their endpoints, and the models they configured.

    Read once and held, so the provider list and the per-provider model lists are derived from
    a single view of the settings rather than from two reads that could straddle a write.
    """

    def __init__(
        self,
        custom_providers: list[str],
        text_models: dict[str, str],
        image_models: dict[str, str],
        stt_models: Optional[dict[str, str]] = None,
        offer: Optional[ProviderOffer] = None,
        endpoint_kinds: Optional[Any] = None,
    ) -> None:
        self.custom_providers = custom_providers
        self.text_models = text_models
        self.image_models = image_models
        #: Each endpoint's speech model (its card's ``stt_model``), where it names one.
        self.stt_models = dict(stt_models or {})
        #: Which shipped providers can be used here; None lists every one.
        self.offer = offer
        #: What kind of endpoint each id is (§5.4), for a picker's hint and CPU | GPU level.
        self.endpoint_kinds = endpoint_kinds

    @classmethod
    def read(cls, ctx: Any) -> CatalogInputs:
        """Read them off ``ctx``, degrading to empty rather than refusing to open the dialog.

        Best-effort on purpose: a providers.toml that will not parse should cost the custom
        endpoints and the configured-model hints, not the whole window. The failure is LOGGED
        though — the previous version swallowed it silently, and what it was actually
        swallowing was an ``AttributeError``: it asked the context for ``llm_settings()``, a
        method it does not have. So every call returned empty, no custom endpoint ever reached
        a Provider dropdown, and the configured-model merge never ran. A bare ``except`` around
        a mistyped attribute turns a crash into a feature that quietly does nothing.
        """
        try:
            llm = ctx.repo.llm_settings()
        except Exception:  # boundary: the dialog must still open
            logger.exception(
                "ai_settings: could not read the LLM settings for the catalog"
            )
            return cls([], {}, {})
        custom = list(llm.custom_providers())
        text: dict[str, str] = {}
        image: dict[str, str] = {}
        for provider in list(LLM_PROVIDERS) + custom:
            # `subsection`, not getattr: a custom endpoint lives in a dict, and getattr would
            # silently skip exactly the providers with no curated models — the ones that need
            # their configured id offered most.
            sub = llm.subsection(provider)
            if sub is None:
                continue
            text[provider] = str(getattr(sub, "text_model", "") or "")
            image[provider] = str(getattr(sub, "image_model", "") or "")
        stt = {provider: llm.endpoint_models(provider, "stt") for provider in custom}
        from omnia.core.intelligence.providers.hub.views import endpoint_kinds_reader

        return cls(
            custom,
            text,
            image,
            {p: models[0] for p, models in stt.items() if models},
            offer=cls._offer(ctx, llm),
            endpoint_kinds=endpoint_kinds_reader(ctx.repo),
        )

    @staticmethod
    def _offer(ctx: Any, llm: Any) -> Optional[ProviderOffer]:
        """What the pickers list, or None (every provider) when the speech settings cannot be
        read — a picker with too much on it beats a window that does not open."""
        try:
            return ProviderOffer(llm, ctx.repo.tts_settings(), ctx.repo.stt_settings())
        except Exception:  # boundary: the dialog must still open
            logger.exception("ai_settings: could not read the speech settings")
            return None

    def catalog(
        self, fetched_voices: Optional[dict[str, Any]] = None
    ) -> dict[str, object]:
        """The full provider catalog a page bakes in.

        Provider-level only. Smart Notes adds its "Random voice" options on top
        (:func:`~omnia.gui.intelligence.smart_notes.payload.PagePayload.smart_notes_catalog`),
        because what a random choice means belongs to that feature and this window must not
        depend on it. ``stt`` carries the
        speech-to-text engines and the local model sizes, for the Speech recognition default;
        ``stt_sources`` what the playground's two-source pickers offer; ``auto_voice`` the
        Auto-detect voice (``{value, label}``) a Sound default or a sound field may pick.
        """
        from omnia.core.intelligence.providers.hub.views import ModelSources
        from omnia.core.intelligence.providers.hub.views.accounts import stt_options
        from omnia.core.intelligence.providers.hub.views.model_sources import (
            AUTO_VOICES_LABEL,
        )
        from omnia.core.intelligence.providers.presets import AUTO_VOICES
        from omnia.core.intelligence.providers.stt import CLOUD_STT_MODELS, STT_REGISTRY
        from omnia.core.language.i18n import tr

        catalog = catalog_payload(
            fetched_voices,
            self.text_models,
            self.image_models,
            self.custom_providers,
        )
        stt = stt_options()
        engines: Mapping[str, Any] = STT_REGISTRY
        if self.offer is not None:
            stt["providers"] = self.offer.names("stt", stt["providers"])
            engines = self.offer.registry("stt", STT_REGISTRY)
        # An endpoint of the user's own may serve /audio/transcriptions too (omnia-infer does).
        stt["providers"] = [*stt["providers"], *self.custom_providers]
        return {
            **catalog,
            "stt": stt,
            # "Compare with" in the speech playground: one ordered list of providers.
            "stt_sources": {
                "sources": ModelSources(
                    engines,
                    self.custom_providers,
                    endpoint_kinds=self.endpoint_kinds,
                    endpoint_models=self.served_speech,
                    kind="stt",
                    remote_models=lambda name: CLOUD_STT_MODELS.get(name, ()),
                ).payload(),
                "labels": ModelSources.labels(),
            },
            # Each endpoint's speech model, for the Speech recognition default's list.
            "stt_endpoint_models": {
                provider: self.served_speech(provider)
                for provider in self.custom_providers
            },
            # The defaults' pickers: each provider's label, hint and whether it is an endpoint.
            "provider_labels": self._provider_labels(catalog, stt["providers"]),
            "model_source_labels": ModelSources.labels(),
            # Auto-detect, a voice: Omnia's default Sound voice, a sound field's.
            "auto_voice": {"value": AUTO_VOICES, "label": tr(AUTO_VOICES_LABEL)},
        }

    def served_speech(self, provider: str) -> list[str]:
        """The speech model endpoint ``provider`` serves (chosen on its card), as a list."""
        model = self.stt_models.get(provider, "")
        return [model] if model else []

    def _provider_labels(
        self, catalog: dict[str, Any], stt_providers: list[str]
    ) -> dict[str, dict[str, dict[str, object]]]:
        """``{"llm" | "tts" | "stt": {name: {label, hint, endpoint}}}`` for every listed
        provider (ADR-073)."""
        from omnia.core.intelligence.providers.hub.views import ProviderLabels
        from omnia.core.intelligence.providers.llm.registry import LLM_REGISTRY
        from omnia.core.intelligence.providers.stt import STT_REGISTRY
        from omnia.core.intelligence.providers.tts.registry import TTS_REGISTRY

        llm = [*catalog["llm_providers"], *catalog["image_providers"]]
        return {
            "llm": ProviderLabels(LLM_REGISTRY, self.endpoint_kinds).tags(llm),
            "tts": ProviderLabels(TTS_REGISTRY, self.endpoint_kinds).tags(
                catalog["tts_providers"]
            ),
            "stt": ProviderLabels(STT_REGISTRY, self.endpoint_kinds).tags(
                stt_providers
            ),
        }

    #: What adding or removing an endpoint, or saving a card, can change: the language models'
    #: lists and the speech recognition ones (an endpoint may serve /audio/transcriptions).
    ENDPOINT_KEYS = (
        "llm_providers",
        "tts_providers",
        "image_providers",
        "text_models",
        "image_models",
        "stt",
        "stt_sources",
        "stt_endpoint_models",
    )

    def endpoint_catalog(self) -> dict[str, object]:
        """Just the parts an endpoint being added, removed or saved invalidates.

        Sent back with the click that changed them, so no tab of the page holds a provider list
        the config has moved past. The voices are not in it: no endpoint changes them.
        """
        full = self.catalog()
        half: dict[str, object] = {key: full[key] for key in self.ENDPOINT_KEYS}
        # The language and speech models' tags: the voice ones are not this half's.
        tags = cast("dict[str, object]", full["provider_labels"])
        half["provider_labels"] = {
            "llm": tags["llm"],
            "tts": tags["tts"],
            "stt": tags["stt"],
        }
        return half
