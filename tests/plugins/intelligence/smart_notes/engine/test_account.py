"""Pure tests for Smart Notes' models-in-use (the provider-level helpers are in core)."""

from __future__ import annotations

from omnia.core.components.config.models import (
    LLMSettings,
    OpenAICompatibleLLMSettings,
    TTSSettings,
)
from omnia.plugins.intelligence.smart_notes.config import (
    SmartNotesFieldConfig,
    SmartNotesNoteTypeConfig,
    SmartNotesSettings,
)
from omnia.plugins.intelligence.smart_notes.engine.account import models_in_use


def _keys(rows) -> list[tuple[str, str, str]]:
    """What each row is counted under, without the label shown."""
    return [(row["provider"], row["model"], row["voice"]) for row in rows]


def _sound(*fields, llm=None, tts=None) -> list[tuple[str, str, str]]:
    """The sound rows of a note type whose tts fields are ``fields``."""
    rows = [
        SmartNotesFieldConfig(field=f"Audio{i}", type="tts", **field)
        for i, field in enumerate(fields)
    ]
    models = models_in_use(_settings(rows), llm or _llm(), tts or TTSSettings())
    return _keys(models["sound"])


def _endpoints() -> LLMSettings:
    return LLMSettings.parse_obj(
        {
            "custom": {
                "home-server": {"tts_model": "kokoro-82m", "text_model": "qwen"},
                "other": {"text_model": "llama"},
            }
        }
    )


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
        models = models_in_use(_settings(), _llm(), TTSSettings())

        assert _keys(models["text"]) == [("openai", "gpt-text", "")]
        assert _keys(models["image"]) == [("openai", "gpt-image", "")]
        assert _keys(models["sound"]) == [("google_translate", "", "")]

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
        assert ("gemini", "gemini-2.0-flash", "") in _keys(models["text"])

    def test_a_blank_override_is_the_central_default(self):
        fields = [
            SmartNotesFieldConfig(field="A", type="text"),
            SmartNotesFieldConfig(field="B", type="text"),
            SmartNotesFieldConfig(field="Pic", type="image"),
        ]
        models = models_in_use(_settings(fields), _llm(), TTSSettings())
        assert _keys(models["text"]) == [("openai", "gpt-text", "")]
        assert _keys(models["image"]) == [("openai", "gpt-image", "")]

    def test_a_provider_named_alone_uses_its_own_configured_model(self):
        """Not the default provider's model, which that provider would never be asked for."""
        fields = [
            SmartNotesFieldConfig(field=f, type="text", provider=f"custom:{f}")
            for f in ("home-server", "other")
        ]
        rows = models_in_use(_settings(fields), _endpoints(), TTSSettings())["text"]

        assert _keys(rows)[1:] == [
            ("custom:home-server", "qwen", ""),
            ("custom:other", "llama", ""),
        ]

    def test_each_row_is_named_as_it_was_configured(self):
        fields = [
            SmartNotesFieldConfig(field="A", type="text", provider="custom:other"),
            SmartNotesFieldConfig(field="B", type="text", provider="gemini"),
        ]
        rows = models_in_use(_settings(fields), _endpoints(), TTSSettings())["text"]

        assert [r["label"] for r in rows][1:] == ["other", "Gemini (AI Studio)"]


class TestTheSoundInUse:
    def test_the_model_a_field_names_else_its_endpoint_s(self):
        endpoint = {"provider": "custom:home-server", "voice": "af_heart"}

        assert _sound(endpoint, {**endpoint, "model": "vieneu"}, llm=_endpoints())[
            1:
        ] == [
            ("custom:home-server", "kokoro-82m", "af_heart"),
            ("custom:home-server", "vieneu", "af_heart"),
        ]

    def test_a_field_left_blank_is_the_default_s_model_and_voice(self):
        tts = TTSSettings(
            provider="custom:home-server", endpoint_model="m", endpoint_voice="v"
        )

        assert _sound({}, llm=_endpoints(), tts=tts) == [
            ("custom:home-server", "m", "v")
        ]

    def test_a_provider_with_no_model_has_none(self):
        assert ("edge_tts", "", "en-US-AriaNeural") in _sound(
            {"provider": "edge_tts", "voice": "en-US-AriaNeural", "model": "stale"}
        )

    def test_a_random_voice_lists_every_candidate(self):
        # Each note is spoken by one of them, and usage is recorded per concrete voice, so the
        # tab must list each one or the recorded calls never join to a row.
        sound = _sound({"provider": "edge_tts", "voice": "random:vi"})

        assert ("edge_tts", "", "vi-VN-HoaiMyNeural") in sound
        assert ("edge_tts", "", "vi-VN-NamMinhNeural") in sound
        assert all(voice != "random:vi" for _, _, voice in sound)

    def test_a_random_voice_of_an_endpoint_lists_the_ones_it_remembers(self):
        field = {"provider": "custom:home-server", "voice": "random:vi:an|nam"}

        assert _sound(field, llm=_endpoints())[1:] == [
            ("custom:home-server", "kokoro-82m", "an"),
            ("custom:home-server", "kokoro-82m", "nam"),
        ]

    def test_a_random_voice_without_a_provider_is_the_default(self):
        # Generation degrades it to Auto-detect, so that is what it calls.
        assert _sound({"voice": "random:vi"}) == [("google_translate", "", "")]

    def test_a_deleted_engine_with_no_endpoint_is_listed_as_chosen(self):
        assert _sound({"provider": "kokoro", "voice": "af_heart"})[1:] == [
            ("kokoro", "", "af_heart")
        ]
