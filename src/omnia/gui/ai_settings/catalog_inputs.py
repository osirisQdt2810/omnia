"""What a live settings context contributes to the provider catalog.

The catalog itself (:mod:`omnia.core.providers.views.catalog`) is a pure module: it knows the
shipped providers and their curated model ids, and takes everything user-specific as arguments.
This is the other half — reading those arguments off a context — and it lives here, in one
place, because three readers need it and they must not disagree: the AI settings window bakes
it, the Smart Notes dialog bakes it, and adding or removing an endpoint rebuilds it.
The windows bake the catalog once, when they open. The AI settings window then lets the user
add and remove their own endpoints while it is open, so it has to rebuild the same thing from
the same reader; a second derivation of "which providers exist" is how a removed endpoint
stayed on offer in one picker after it had gone from another.
"""

from __future__ import annotations

from typing import Any, Optional, cast

from omnia.core.logging import get_logger
from omnia.core.providers.llm import LLM_PROVIDERS
from omnia.core.providers.views.catalog import catalog_payload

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
    ) -> None:
        self.custom_providers = custom_providers
        self.text_models = text_models
        self.image_models = image_models
        #: Each endpoint's speech model (its card's ``stt_model``), where it names one.
        self.stt_models = dict(stt_models or {})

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
        return cls(
            custom, text, image, {p: models[0] for p, models in stt.items() if models}
        )

    def catalog(
        self, fetched_voices: Optional[dict[str, Any]] = None
    ) -> dict[str, object]:
        """The full provider catalog a page bakes in.

        Provider-level only. Smart Notes adds its "Random voice" options on top
        (:func:`~omnia.gui.smart_notes.html.smart_notes_catalog`), because what a random choice
        means belongs to that feature and this window must not depend on it. ``stt`` carries the
        speech-to-text engines and the local model sizes, for the Speech recognition default;
        ``stt_sources`` what the playground's two-source pickers offer.
        """
        from omnia.core.providers.stt import CLOUD_STT_MODELS, STT_REGISTRY
        from omnia.core.providers.views import ModelSources
        from omnia.core.providers.views.accounts import stt_options

        catalog = catalog_payload(
            fetched_voices,
            self.text_models,
            self.image_models,
            self.custom_providers,
        )
        stt = stt_options()
        # An endpoint of the user's own may serve /audio/transcriptions too (omnia-infer does).
        stt["providers"] = [*stt["providers"], *self.custom_providers]
        return {
            **catalog,
            "stt": stt,
            # "Compare with" in the speech playground: Builtin sizes, or Remote endpoints.
            "stt_sources": {
                "sources": ModelSources(
                    STT_REGISTRY,
                    self.custom_providers,
                    endpoint_models=self.served_speech,
                    kind="stt",
                    remote_models=lambda name: CLOUD_STT_MODELS.get(name, ()),
                ).payload(),
                "labels": ModelSources.labels(),
            },
            # Each endpoint's speech model, for the Speech recognition default's Remote list.
            "stt_endpoint_models": {
                provider: self.served_speech(provider)
                for provider in self.custom_providers
            },
            # The defaults' two-source pickers: each provider's tag and source, and the words.
            "provider_labels": self._provider_labels(catalog, stt["providers"]),
            "model_source_labels": ModelSources.labels(),
        }

    def served_speech(self, provider: str) -> list[str]:
        """The speech model endpoint ``provider`` serves (chosen on its card), as a list."""
        model = self.stt_models.get(provider, "")
        return [model] if model else []

    @staticmethod
    def _provider_labels(
        catalog: dict[str, Any], stt_providers: list[str]
    ) -> dict[str, dict[str, dict[str, object]]]:
        """``{"llm" | "tts" | "stt": {name: {label, builtin}}}`` for every listed provider."""
        from omnia.core.providers.llm.registry import LLM_REGISTRY
        from omnia.core.providers.stt import STT_REGISTRY
        from omnia.core.providers.tts.registry import TTS_REGISTRY
        from omnia.core.providers.views import ProviderLabels

        llm = [*catalog["llm_providers"], *catalog["image_providers"]]
        return {
            "llm": ProviderLabels(LLM_REGISTRY).tags(llm),
            "tts": ProviderLabels(TTS_REGISTRY).tags(catalog["tts_providers"]),
            "stt": ProviderLabels(STT_REGISTRY).tags(stt_providers),
        }

    def llm_catalog(self) -> dict[str, object]:
        """Just the parts an endpoint being added or removed invalidates.

        Sent back with the click that changed them, so the page never holds a provider list
        the config has moved past.
        """
        full = self.catalog()
        keys = ("llm_providers", "image_providers", "text_models", "image_models")
        half: dict[str, object] = {key: full[key] for key in keys}
        # Only the language models' tags: the speech and voice ones are not this half's.
        tags = cast("dict[str, object]", full["provider_labels"])
        half["provider_labels"] = {"llm": tags["llm"]}
        return half
