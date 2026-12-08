"""Pure helper for the usage table: the models Smart Notes' rules will actually call.

No Anki imports. :func:`models_in_use` gathers the distinct (provider, model/voice) pairs a
collection's Smart Notes config will call, per kind (text / image / sound), substituting the
central ``[llm]`` / ``[tts]`` defaults where a field leaves its override blank. It starts from
:func:`omnia.core.intelligence.providers.hub.views.accounts.central_models` — the rows every profile lists — and
adds what only Smart Notes knows: its per-field pins and the candidates of a "Random voice". The
join with recorded usage, the default picker and the Keys cards are provider-level and live in
:mod:`omnia.core.intelligence.providers.hub.views.accounts`.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from omnia.core.intelligence.providers.hub.views.accounts import (
    Row,
    canonical_llm_provider,
    central_models,
    llm_default_model,
    usage_label,
)
from omnia.core.intelligence.providers.presets import AUTO_VOICES
from omnia.core.intelligence.providers.tts import voices_for
from omnia.plugins.intelligence.smart_notes.engine.voice.voice_pick import RandomVoice

if TYPE_CHECKING:
    from omnia.core.components.config.models import LLMSettings, TTSSettings
    from omnia.plugins.intelligence.smart_notes.config import (
        SmartNotesFieldConfig,
        SmartNotesSettings,
    )

# A field's stored ``type`` (text / image / tts) → the usage "kind" the recorder uses.
_TYPE_TO_KIND = {"text": "text", "image": "image", "tts": "sound"}


def _sound_voices(field: SmartNotesFieldConfig) -> list[str]:
    """The voice ids a sound field may call, as the usage recorder will name them.

    One for a pinned voice, ``"(default)"`` for Auto-detect (blank or ``AUTO_VOICES``), and
    EVERY candidate for a "Random voice" choice — each note is spoken by one of them, so each
    collects its own usage row. A random choice generation would degrade to Auto-detect (malformed, no provider
    pinned, no candidate) is listed as ``"(default)"``, which is what it then calls.
    """
    if field.voice == AUTO_VOICES:
        return ["(default)"]
    choice = RandomVoice.parse(field.voice)
    if choice is None:
        return [field.voice or "(default)"]
    picks = choice.candidates(voices_for(field.provider)) if field.provider else []
    return [pick.voice for pick in picks] or ["(default)"]


def models_in_use(
    settings: SmartNotesSettings, llm: LLMSettings, tts: TTSSettings
) -> dict[str, list[Row]]:
    """Return the distinct (provider, model) pairs in use, grouped by kind.

    Walks every per-note-type field, mapping its ``type`` to a kind (text/image/sound) and
    its (provider, model/voice) — substituting the central default provider/model when a
    field's override is blank. The central default for each kind is always included (via
    :func:`~omnia.core.intelligence.providers.hub.views.accounts.central_models`), so an unconfigured collection
    still lists something.

    Returns:
        ``{"text": [...], "image": [...], "sound": [...]}`` where each entry is
        ``{"provider": p, "model": m}`` (for sound, ``model`` is the voice or "(default)").
    """
    out = central_models(llm, tts)
    seen = {
        kind: {(row["provider"], row["model"]) for row in rows}
        for kind, rows in out.items()
    }

    def add(kind: str, provider: str, model: str, configured: str) -> None:
        key = (provider, model)
        if key not in seen[kind]:
            seen[kind].add(key)
            out[kind].append(
                {
                    "provider": provider,
                    "model": model,
                    # Named as configured: an endpoint by its label, not its class's name.
                    "label": usage_label(kind, configured),
                }
            )

    for note_type in settings.note_types:
        for field in note_type.fields:
            kind = _TYPE_TO_KIND.get(field.type)
            if kind is None:
                continue
            if kind == "sound":
                provider = field.provider or tts.provider
                for voice in _sound_voices(field):
                    add("sound", provider, voice, provider)
            else:
                provider = field.provider or llm.provider
                model = field.model or llm_default_model(llm, kind) or "(default)"
                add(kind, canonical_llm_provider(provider), model, provider)
    return out
