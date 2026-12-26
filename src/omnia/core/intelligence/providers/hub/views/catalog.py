"""Thin, functions-only aggregator over the provider-layer catalog data.

The provider/model/voice/language LITERALS live WITH the providers — the LLM data in
:mod:`omnia.core.intelligence.providers.llm` (``LLM_PROVIDERS``/``_TEXT_MODELS``/``_IMAGE_MODELS``), and the
TTS data in :mod:`omnia.core.intelligence.providers.tts` (``TTS_PROVIDERS``/``LANGUAGES`` + each provider's
own ``CURATED_VOICES`` aggregated via :func:`~omnia.core.intelligence.providers.tts.voices_for`). This module
holds ONLY the functions that shape that data into the payload the Smart Notes page bakes in;
it declares no provider literals of its own (just the generation-kind markers). Two rules keep
the dropdowns from going stale:

* a user's own saved model/voice string is ALWAYS preserved by the GUI even if it is not in the
  list (the dialog merges it in), so a missing entry never loses a configured value;
* the LLM provider subset offered for generation is intentionally smaller than every registered
  provider — ``openrouter`` already fronts the hosted OpenAI-compatible family, so the raw
  ``openai`` name is omitted from the *generation* picker. A server you run yourself is offered
  as the NAMED endpoint the user added for it, which :func:`providers_with_custom` appends; the
  single ``openai_compatible`` slot that used to stand for one is retired (ADR-022).

Imports nothing from ``aqt``/``anki`` (tests headless). It imports the provider PACKAGES (data
+ the voice aggregation) but never a concrete provider module, and the provider packages never
import this one (the dependency runs one way).
"""

from __future__ import annotations

from omnia.core.intelligence.providers.llm import (
    _IMAGE_MODELS,
    _TEXT_MODELS,
    LLM_PROVIDERS,
)
from omnia.core.intelligence.providers.tts import (
    LANGUAGES,
    TTS_PROVIDERS,
    TTSVoice,
    aggregated_voices,
    offered_voices,
    voices_for,
)
from omnia.core.intelligence.providers.tts.voices import _LANGUAGE_ONLY_TTS_PROVIDERS
from omnia.core.language.i18n import t, tr

# Re-exported (for back-compat with existing importers/tests) so callers can keep doing
# ``from ...catalog import LLM_PROVIDERS / TTS_PROVIDERS / TTSVoice / LANGUAGES / voices_for``
# even though the data now lives in the provider packages.
__all__ = [
    "KIND_IMAGE",
    "KIND_TEXT",
    "KIND_TTS",
    "LANGUAGES",
    "LLM_PROVIDERS",
    "TTS_PROVIDERS",
    "TTSVoice",
    "catalog_payload",
    "image_models",
    "models_for",
    "providers_for",
    "text_models",
    "voice_options_for_language",
    "voices_for",
]

# Generation kinds a Smart Notes field can have (mirrors SmartNotesFieldConfig.type).
KIND_TEXT = "text"
KIND_IMAGE = "image"
KIND_TTS = "tts"

# ISO 639-1 code → display name, for labelling the synthetic language-only TTS options.
_LANGUAGE_LABELS: dict[str, str] = {lang["code"]: lang["label"] for lang in LANGUAGES}


def providers_for(kind: str) -> list[str]:
    """Return the provider names offered for a generation ``kind``.

    text → every LLM provider; image → the LLM providers that CAN generate images (the keys of
    ``_IMAGE_MODELS`` — openrouter has no image endpoint, so it is excluded and never offered
    for an image field); tts → the TTS providers.

    The SHIPPED providers only. A server you run yourself may serve ``/images/generations`` too,
    and only its operator knows what the model is called — it is a named endpoint, which
    :func:`providers_with_custom` appends to the text and the image list alike.
    """
    if kind == KIND_TTS:
        return list(TTS_PROVIDERS)
    if kind == KIND_IMAGE:
        return list(_IMAGE_MODELS)
    return list(LLM_PROVIDERS)


def text_models(provider: str) -> list[str]:
    """Return the curated text-model ids for ``provider`` (empty if unknown)."""
    return list(_TEXT_MODELS.get(provider, []))


def image_models(provider: str) -> list[str]:
    """Return the curated image-model ids for ``provider`` (empty if unknown)."""
    return list(_IMAGE_MODELS.get(provider, []))


def models_for(provider: str, kind: str) -> list[str]:
    """Return the model ids for ``provider`` under ``kind`` (image list for image, else text)."""
    return image_models(provider) if kind == KIND_IMAGE else text_models(provider)


def _merged_voices(
    fetched: dict[str, list[TTSVoice]] | None = None,
) -> dict[str, list[TTSVoice]]:
    """The curated voices UNIONed with ``fetched`` (the Refresh result), per provider.

    A fetched entry wins on its voice id — it carries the service's own metadata — and every
    curated voice survives whether or not the fetch returned it. Fetched-only providers are
    added. This is the single merge rule both the per-language options and the ``voices``
    payload share, and it is the same rule ``EdgeTTS.list_voices`` already applies internally.

    It REPLACED the curated list per provider until 2026-09-17, on the assumption that a
    provider present in ``fetched`` had been fully enumerated. That is true of edge_tts (322
    voices) and false of the rest: ``refresh_voices`` caches whatever a provider answered, and a
    provider that cannot enumerate offline answers with its own curated seed. So the cache held
    a SNAPSHOT of the seed — and because the cache lives in the synced collection and outlives
    any release, that snapshot then shadowed the seed forever. Seven en-US voices added to
    ``GoogleCloudTTS.CURATED_VOICES`` did not appear in the picker on a profile that had ever
    pressed Refresh, and no amount of reinstalling or restarting helped: the code had them, the
    dropdown did not. A union cannot hide a voice this build knows about.
    """
    merged = {provider: offered_voices(provider) for provider in aggregated_voices()}
    for provider, voices in (fetched or {}).items():
        by_id = {voice.voice: voice for voice in merged.get(provider, [])}
        by_id.update({voice.voice: voice for voice in voices})
        merged[provider] = list(by_id.values())
    return merged


def _options_for_language(
    lang: str, all_voices: list[TTSVoice]
) -> list[dict[str, str]]:
    """Build a language's voice options from an already-flattened, already-merged voice list.

    The free language-only providers come first (synthetic empty-voice options), then every
    named voice whose ``lang_code`` matches.
    """
    from omnia.core.components.config.models import custom_provider_label

    label = tr(_LANGUAGE_LABELS.get(lang, lang))
    options: list[dict[str, str]] = [
        {
            "value": f"{provider}:",
            "label": t(
                "{provider} · {language} (auto voice)",
                "{provider} · {language} (giọng tự động)",
                provider=provider,
                language=label,
            ),
        }
        for provider in _LANGUAGE_ONLY_TTS_PROVIDERS
    ]
    # An endpoint of the learner's own is named by its label, as every picker names it.
    options.extend(
        {
            "value": f"{v.provider}:{v.voice}",
            "label": " · ".join(
                part
                for part in (
                    custom_provider_label(v.provider) or v.provider,
                    v.name,
                    v.gender,
                )
                if part
            ),
        }
        for v in all_voices
        if v.lang_code == lang
    )
    return options


def voice_options_for_language(
    lang: str, fetched: dict[str, list[TTSVoice]] | None = None
) -> list[dict[str, str]]:
    """Return the cross-provider voice options for ``lang`` as ``{value, label}`` dicts.

    Gathers every voice (across ALL providers) whose ``lang_code`` matches ``lang``, as
    ``{"value": "<provider>:<voice>", "label": "<provider> · <name> · <gender>"}``. With
    ``fetched`` given (a provider→voices map from Refresh), that provider's fetched voices
    replace its curated seed so the dropdown reflects the full enumerated set.

    Every language also gets one synthetic option per language-only provider (e.g.
    ``google_translate``): it has no named voices but serves any language for free, so the
    option's voice is empty and synthesis uses the language directly.

    Args:
        lang: The ISO 639-1 language code to filter by.
        fetched: Optional fetched voices per provider (merged over the seed).

    Returns:
        The voice options for that language: the free language-only providers first, then every
        named voice whose ``lang_code`` matches.
    """
    all_voices = [v for voices in _merged_voices(fetched).values() for v in voices]
    return _options_for_language(lang, all_voices)


def providers_with_custom(
    custom: list[str] | None = None, shipped: list[str] | None = None
) -> list[str]:
    """``shipped`` (default: every LLM provider) plus the user's own endpoints, in that order.

    Shipped first because they are what a fresh profile has; the custom ones are appended in
    the order they were added, so the list does not reshuffle when one is edited.

    ``shipped`` is a parameter because the image picker offers a narrower set — only providers
    that actually have an images endpoint — and a custom endpoint belongs in BOTH lists, being
    an openai-compatible instance. One function so the two lists cannot disagree about which
    endpoints exist.

    Takes the names rather than reading settings, so the catalog stays a pure module: what a
    user has configured is the caller's to know.
    """
    base = list(LLM_PROVIDERS) if shipped is None else list(shipped)
    return base + [name for name in (custom or []) if name]


def _models_with_configured(
    curated: dict[str, list[str]], configured: dict[str, str] | None
) -> dict[str, list[str]]:
    """The curated model ids per provider, with each provider's CONFIGURED id folded in.

    A provider whose ids belong to its operator — a self-hosted endpoint — has no curated list
    that could be right for anyone, so the picker would offer nothing but "(inherit)" and the
    model the user actually set would be unreachable per field. Merging the configured id in is
    the only honest list such a provider can have.

    A union, not a replacement, and the configured id is appended rather than prepended: for a
    provider that DOES have a curated list, the curated order is a recommendation and should
    survive.
    """
    merged = {provider: list(ids) for provider, ids in curated.items()}
    for provider, model in (configured or {}).items():
        model = str(model or "").strip()
        if not model:
            continue
        ids = merged.setdefault(provider, [])
        if model not in ids:
            ids.append(model)
    return merged


def catalog_payload(
    fetched_voices: dict[str, list[TTSVoice]] | None = None,
    configured_text_models: dict[str, str] | None = None,
    configured_image_models: dict[str, str] | None = None,
    custom_providers: list[str] | None = None,
) -> dict[str, object]:
    """Build the JSON-able catalog the Smart Notes page bakes in to drive its dropdowns.

    Shape::

        {
          "llm_providers": [...],            # for text/image kinds
          "tts_providers": [...],            # for the tts kind
          "text_models":  {provider: [id, ...]},
          "image_models": {provider: [id, ...]},
          "voices":       {provider: [{"voice", "label", "language", "gender", "model"}, ...]},
          "auto_voice_options": {lang: [{"value", "label"}, ...]},  # the Auto-detect editor
        }

    The page reads ``llm_providers``/``tts_providers`` to fill the Provider dropdown by kind,
    ``text_models``/``image_models`` to fill the Model dropdown, ``voices`` to fill the per-row
    Voice dropdown, and ``auto_voice_options`` to fill each language's Auto-detect dropdown.

    Args:
        fetched_voices: Optional Refresh result (provider→voices) merged over the seed when
            building ``auto_voice_options``/``voices`` (offline-safe: ``None`` uses the seed).
        configured_text_models: Each provider's currently configured text model, folded into
            its list so a self-hosted endpoint's own id is selectable per field.
        configured_image_models: The same for image models.
        custom_providers: The user's own endpoint ids, offered beside the shipped providers.
    """
    providers = providers_with_custom(custom_providers)
    # Aggregate + merge the fetched voices ONCE, then reuse for both the per-language options
    # and the per-provider ``voices`` payload (no re-aggregation per language).
    voices_by_provider = _merged_voices(fetched_voices)
    all_voices = [v for voices in voices_by_provider.values() for v in voices]
    return {
        "llm_providers": providers,
        # Custom endpoints appear here too. They ARE openai-compatible instances, which is an
        # image-capable provider, and their key card offers an Image model field — leaving
        # them out of this list made that field inert: the value saved, and no picker in the
        # UI could ever select the endpoint it belonged to.
        "image_providers": providers_with_custom(
            custom_providers, providers_for(KIND_IMAGE)
        ),
        # The learner's endpoints too: any of them speaks /audio/speech through the model
        # picked on its card (omnia-infer's Kokoro, Piper, viet-tts…), one provider list as
        # everywhere else (§5.4). Their voices are in ``voices`` once fetched.
        "tts_providers": providers_with_custom(custom_providers, list(TTS_PROVIDERS)),
        # The names in Omnia's current language: the payload is baked into a page as it is.
        "languages": [
            {"code": lang["code"], "label": tr(lang["label"])} for lang in LANGUAGES
        ],
        "auto_voice_options": {
            lang["code"]: _options_for_language(lang["code"], all_voices)
            for lang in LANGUAGES
            if lang["code"]
        },
        # Keyed over `providers`, not LLM_PROVIDERS: a custom endpoint has no curated ids, so
        # without an entry of its own the picker would find nothing for it — not even the model
        # the user configured, which is merged in below.
        "text_models": _models_with_configured(
            {p: text_models(p) for p in providers}, configured_text_models
        ),
        "image_models": _models_with_configured(
            {p: image_models(p) for p in providers}, configured_image_models
        ),
        "voices": {
            provider: [
                {
                    "voice": v.voice,
                    "label": v.label,
                    "language": v.language,
                    "gender": v.gender,
                    "model": v.model,
                }
                for v in voices
            ]
            for provider, voices in voices_by_provider.items()
        },
    }
