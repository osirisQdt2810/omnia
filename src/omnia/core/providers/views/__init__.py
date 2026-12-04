"""The provider data shaped for the settings pages: pure, no ``aqt``/``anki``.

* :mod:`.catalog` — the provider/model/voice catalog the Smart Notes and AI settings pages bake
  in;
* :mod:`.accounts` — the AI settings window's rows: usage, central defaults, key cards, credit
  notes and the per-feature preset cards.
"""

from __future__ import annotations

from omnia.core.providers.views.accounts import (
    KEY_CARD_SPECS,
    Row,
    canonical_llm_provider,
    central_models,
    credit_note,
    default_models,
    feature_preset_cards,
    key_cards,
    llm_default_model,
    merge_usage,
    stt_options,
)
from omnia.core.providers.views.catalog import (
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

__all__ = [
    "KEY_CARD_SPECS",
    "KIND_IMAGE",
    "KIND_TEXT",
    "KIND_TTS",
    "Row",
    "canonical_llm_provider",
    "catalog_payload",
    "central_models",
    "credit_note",
    "default_models",
    "feature_preset_cards",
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
