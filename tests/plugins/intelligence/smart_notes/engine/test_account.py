"""Pure tests for Smart Notes' models-in-use (the provider-level helpers are in core)."""

from __future__ import annotations

from omnia.core.components.config.models import (
    LLMSettings,
    OpenAICompatibleLLMSettings,
    TTSSettings,
)
from omnia.core.intelligence.providers.hub.views.accounts import merge_usage
from omnia.plugins.intelligence.smart_notes.config import (
    SmartNotesFieldConfig,
    SmartNotesNoteTypeConfig,
    SmartNotesSettings,
)
from omnia.plugins.intelligence.smart_notes.engine.account import (
    models_in_use as _models_in_use,
)


def models_in_use(*args):
    """The (provider, model) pairs in use, per kind: the join key, without the shown label."""
    return {
        kind: [{"provider": row["provider"], "model": row["model"]} for row in rows]
        for kind, rows in _models_in_use(*args).items()
    }


def _settings(fields=None) -> SmartNotesSettings:
    return SmartNotesSettings(
        note_types=[
            SmartNotesNoteTypeConfig(
                note_type="Vocab", base_field="Word", fields=fields or []
            )
        ]
    )


def _llm() -> LLMSettings:
    return LLMSettings(
        provider="openai",
        openai=OpenAICompatibleLLMSettings(
            api_key="k", text_model="gpt-text", image_model="gpt-image"
        ),
    )


class TestModelsInUse:
    def test_central_defaults_always_present(self):
        # The config id 'openai' is normalized to the class name 'openai_compatible' (what the
        # usage recorder stores) so the models-in-use rows join against recorded usage.
        models = models_in_use(_settings(), _llm(), TTSSettings())
        assert {"provider": "openai_compatible", "model": "gpt-text"} in models["text"]
        assert {"provider": "openai_compatible", "model": "gpt-image"} in models[
            "image"
        ]
        assert {"provider": "google_translate", "model": "(default)"} in models["sound"]

    def test_field_override_provider_and_model(self):
        fields = [
            SmartNotesFieldConfig(
                field="Meaning",
                type="text",
                provider="gemini",
                model="gemini-2.0-flash",
            )
        ]
        models = models_in_use(_settings(fields), _llm(), TTSSettings())
        assert {"provider": "gemini", "model": "gemini-2.0-flash"} in models["text"]

    def test_blank_override_substitutes_central_default(self):
        fields = [SmartNotesFieldConfig(field="Meaning", type="text")]
        models = models_in_use(_settings(fields), _llm(), TTSSettings())
        # The field inherits the central provider+model; only one distinct text entry. The
        # provider is normalized to the recorder's class name 'openai_compatible'.
        assert models["text"] == [
            {"provider": "openai_compatible", "model": "gpt-text"}
        ]

    def test_sound_uses_voice_as_model(self):
        fields = [
            SmartNotesFieldConfig(field="Audio", type="tts", voice="alloy"),
            SmartNotesFieldConfig(field="Audio2", type="tts"),  # blank voice
        ]
        models = models_in_use(_settings(fields), _llm(), TTSSettings())
        assert {"provider": "google_translate", "model": "alloy"} in models["sound"]
        assert {"provider": "google_translate", "model": "(default)"} in models["sound"]

    def test_a_random_voice_lists_every_candidate(self):
        # Each note is spoken by one of them, and usage is recorded per concrete voice, so the
        # tab must list each one or the recorded calls never join to a row.
        fields = [
            SmartNotesFieldConfig(
                field="Audio", type="tts", provider="edge_tts", voice="random:vi"
            )
        ]
        sound = models_in_use(_settings(fields), _llm(), TTSSettings())["sound"]
        assert {"provider": "edge_tts", "model": "vi-VN-HoaiMyNeural"} in sound
        assert {"provider": "edge_tts", "model": "vi-VN-NamMinhNeural"} in sound
        assert all(row["model"] != "random:vi" for row in sound)

    def test_a_random_voice_of_an_endpoint_lists_the_ones_it_remembers(self):
        fields = [
            SmartNotesFieldConfig(
                field="Audio",
                type="tts",
                provider="custom:home-server",
                voice="random:vi:an|nam",
            )
        ]
        sound = models_in_use(_settings(fields), _llm(), TTSSettings())["sound"]
        assert [r["model"] for r in sound if r["provider"] == "custom:home-server"] == [
            "an",
            "nam",
        ]

    def test_a_random_voice_without_a_provider_is_the_default(self):
        # Generation degrades it to Auto-detect, so that is what it calls.
        fields = [SmartNotesFieldConfig(field="Audio", type="tts", voice="random:vi")]
        sound = models_in_use(_settings(fields), _llm(), TTSSettings())["sound"]
        assert sound == [{"provider": "google_translate", "model": "(default)"}]

    def test_each_row_is_named_as_it_was_configured(self):
        """An endpoint's calls are recorded as ``openai_compatible``; the table names it by
        its label, as every picker does."""
        llm = LLMSettings.parse_obj(
            {"provider": "custom:gpu", "custom": {"gpu": {"base_url": "http://h/v1"}}}
        )
        fields = [
            SmartNotesFieldConfig(field="Meaning", type="text", provider="gemini")
        ]

        rows = _models_in_use(_settings(fields), llm, TTSSettings())["text"]

        assert [(r["provider"], r["label"]) for r in rows] == [
            ("openai_compatible", "gpu"),
            ("gemini", "Gemini (AI Studio)"),
        ]

    def test_distinct_pairs_are_deduped(self):
        fields = [
            SmartNotesFieldConfig(field="A", type="text"),
            SmartNotesFieldConfig(
                field="B", type="text"
            ),  # same inherited (provider,model)
        ]
        models = models_in_use(_settings(fields), _llm(), TTSSettings())
        assert len(models["text"]) == 1

    def test_image_field_uses_image_model(self):
        fields = [SmartNotesFieldConfig(field="Pic", type="image")]
        models = models_in_use(_settings(fields), _llm(), TTSSettings())
        assert models["image"] == [
            {"provider": "openai_compatible", "model": "gpt-image"}
        ]

    def test_openrouter_id_normalized_to_recorder_class_name(self):
        # The recorder writes openai-family rows under the class name 'openai_compatible'; a
        # collection configured with the 'openrouter' id must produce a models-in-use row that
        # joins against that recorded row (M2 regression).
        llm = LLMSettings(
            provider="openrouter",
            openrouter=OpenAICompatibleLLMSettings(api_key="k", text_model="gpt-text"),
        )
        models = models_in_use(_settings(), llm, TTSSettings())["text"]
        rows = [
            {
                "kind": "text",
                "provider": "openai_compatible",
                "model": "gpt-text",
                "calls": 4,
                "in_chars": 10,
                "out_chars": 20,
                "last_used_ts": 5.0,
            }
        ]
        merged = merge_usage(models, rows, "text")
        match = next(m for m in merged if m["model"] == "gpt-text")
        assert match["provider"] == "openai_compatible"
        assert match["calls"] == 4
