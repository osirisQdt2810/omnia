"""Pure helper for the usage table: the models Smart Notes' rules will actually call.

No Anki imports. :func:`models_in_use` gathers the distinct (provider, model, voice) rows a
collection's Smart Notes config will call, per kind (text / image / sound), substituting the
central ``[llm]`` / ``[tts]`` defaults where a field leaves its override blank. It starts from
:func:`omnia.core.intelligence.providers.hub.views.accounts.central_models` — the rows every profile lists — and
adds what only Smart Notes knows: its per-field pins and the candidates of a "Random voice". The
join with recorded usage, the default picker and the Keys cards are provider-level and live in
:mod:`omnia.core.intelligence.providers.hub.views.accounts`.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Optional

from omnia.core.intelligence.providers.hub.provider_configs import ProviderConfigs
from omnia.core.intelligence.providers.hub.views.accounts import (
    Row,
    central_models,
    llm_row,
    sound_row,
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
    """The voices a sound field names, ``""`` standing for the provider's configured one.

    One for a pinned voice, ``""`` for Auto-detect (blank or ``AUTO_VOICES``), and EVERY
    candidate for a "Random voice" choice — each note is spoken by one of them, so each collects
    its own usage row. A random choice generation would degrade to Auto-detect (malformed, no
    provider pinned, no candidate) is ``""``, as Auto-detect is.
    """
    if field.voice == AUTO_VOICES:
        return [""]
    choice = RandomVoice.parse(field.voice)
    if choice is None:
        return [field.voice]
    picks = choice.candidates(voices_for(field.provider)) if field.provider else []
    return [pick.voice for pick in picks] or [""]


def models_in_use(
    settings: SmartNotesSettings,
    llm: LLMSettings,
    tts: TTSSettings,
    configs: Optional[ProviderConfigs] = None,
) -> dict[str, list[Row]]:
    """Return the distinct (provider, model, voice) rows in use, grouped by kind.

    Walks every per-note-type field, mapping its ``type`` to a kind (text/image/sound). What a
    field leaves blank is its provider's configured one, and a blank provider the central
    default. The central default for each kind is always included (via
    :func:`~omnia.core.intelligence.providers.hub.views.accounts.central_models`, which also
    says what ``configs`` is for), so an unconfigured collection still lists something.

    Returns:
        ``{"text": [...], "image": [...], "sound": [...]}`` where each entry is
        ``{"provider", "model", "voice", "label"}`` (``voice`` is ``""`` but for sound).
    """
    configs = configs or ProviderConfigs(None, llm, tts)
    out = central_models(llm, tts, configs)
    for note_type in settings.note_types:
        for field in note_type.fields:
            kind = _TYPE_TO_KIND.get(field.type)
            if kind is None:
                continue
            if kind == "sound":
                rows = [
                    sound_row(configs, field.provider, field.model, voice)
                    for voice in _sound_voices(field)
                ]
            else:
                rows = [llm_row(llm, kind, field.provider, field.model)]
            out[kind].extend(row for row in rows if row not in out[kind])
    return out
