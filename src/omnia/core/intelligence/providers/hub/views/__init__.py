"""The provider data shaped for the settings pages: pure, no ``aqt``/``anki``.

* :mod:`.catalog` — the provider/model/voice catalog the Smart Notes and AI settings pages bake
  in;
* :mod:`.accounts` — the AI settings window's rows: usage, central defaults, key cards and
  credit notes;
* :mod:`.provider_labels` — :class:`ProviderLabels`, the one way a picker names a provider (its
  own name, with a quiet kind hint — ADR-073) and orders endpoints before cloud providers;
* :mod:`.endpoint_kinds` — :class:`EndpointKinds`, what kind of endpoint a ``custom:<label>`` id
  is (this computer's own omnia-infer, one elsewhere, or any other OpenAI-compatible server);
* :mod:`.model_sources` — :class:`ModelSources`, what a model picker offers: one ordered list of
  providers, each with its models;
* :mod:`.model_list_request` — :class:`ModelListRequest`, the page op that asks an endpoint for
  its models and answers the picker by push;
* :mod:`.provider_offer` — :class:`ProviderOffer`, which shipped providers a picker offers (the
  ones that can be set up from here).

Modules:

- ``accounts``: Pure helpers behind the AI settings window: usage rows, central defaults, keys,
  credit.
- ``catalog``: Thin, functions-only aggregator over the provider-layer catalog data.
- ``endpoint_kinds``: What kind of endpoint a ``custom:<label>`` id is, for the picker's hint.
- ``model_list_request``: The page op every model picker asks through: list an endpoint's
  models, answer by push.
- ``model_sources``: What a model picker offers: one ordered list of providers and their models
  (pure).
- ``provider_labels``: How every picker names a provider: its own name, with a quiet kind hint
  (pure).
- ``provider_offer``: Which shipped providers a picker offers: the ones that can be used from
  here (pure).
"""

from __future__ import annotations

from omnia.core.intelligence.providers.hub.views.accounts import (
    KEY_CARD_SPECS,
    Row,
    canonical_llm_provider,
    central_models,
    credit_note,
    default_models,
    key_cards,
    llm_default_model,
    merge_usage,
    stt_options,
)
from omnia.core.intelligence.providers.hub.views.catalog import (
    KIND_IMAGE,
    KIND_TEXT,
    KIND_TTS,
    catalog_payload,
    image_models,
    models_for,
    providers_for,
    providers_with_custom,
    text_models,
    voice_options_for_language,
)
from omnia.core.intelligence.providers.hub.views.endpoint_kinds import (
    EndpointKind,
    EndpointKinds,
    endpoint_kinds_reader,
)
from omnia.core.intelligence.providers.hub.views.model_list_request import (
    ModelListRequest,
)
from omnia.core.intelligence.providers.hub.views.model_sources import ModelSources
from omnia.core.intelligence.providers.hub.views.provider_labels import ProviderLabels
from omnia.core.intelligence.providers.hub.views.provider_offer import ProviderOffer

__all__ = [
    "KEY_CARD_SPECS",
    "KIND_IMAGE",
    "KIND_TEXT",
    "KIND_TTS",
    "EndpointKind",
    "EndpointKinds",
    "ModelListRequest",
    "ModelSources",
    "ProviderLabels",
    "ProviderOffer",
    "Row",
    "canonical_llm_provider",
    "catalog_payload",
    "central_models",
    "credit_note",
    "default_models",
    "endpoint_kinds_reader",
    "image_models",
    "key_cards",
    "llm_default_model",
    "merge_usage",
    "models_for",
    "providers_for",
    "providers_with_custom",
    "stt_options",
    "text_models",
    "voice_options_for_language",
]
