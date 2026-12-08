"""``ModelPins``: the Smart Notes fields that pin a provider's model, and one pin cleared."""

from __future__ import annotations

from omnia.core.intelligence.providers.presets import AIChoice, ModelPlace
from omnia.plugins.intelligence.smart_notes.config import SmartNotesSettings
from omnia.plugins.intelligence.smart_notes.engine.models import ModelPins


def _settings() -> SmartNotesSettings:
    return SmartNotesSettings.parse_obj(
        {
            "note_types": [
                {
                    "note_type": "Vocab",
                    "base_field": "Word",
                    "fields": [
                        {
                            "field": "Audio",
                            "type": "tts",
                            "provider": "custom:gpu",
                            "model": "kokoro-82m",
                            "voice": "af_heart",
                        },
                        {
                            "field": "Meaning",
                            "type": "text",
                            "provider": "custom:gpu",
                            "model": "qwen3-4b",
                            "prompt": "Explain {{Word}}",
                        },
                        # A provider with its own configured model: no model pinned.
                        {"field": "Example", "type": "text", "provider": "gemini"},
                        {"field": "Note", "type": "text"},
                    ],
                }
            ]
        }
    )


class TestPlaces:
    def test_one_place_per_field_pinning_a_provider_and_a_model(self):
        places = ModelPins(_settings()).places()

        assert [(p.owner, p.key, p.kind) for p in places] == [
            ("smart_notes", "Vocab\nAudio", "tts"),
            ("smart_notes", "Vocab\nMeaning", "text"),
        ]
        assert places[0].choice == AIChoice(
            "custom:gpu", "kokoro-82m", voice="af_heart"
        )
        assert str(places[0].label) == "Smart Notes · Vocab · Audio"
        assert places[0].after is ModelPlace.TO_DEFAULT
        assert {p.source for p in places} == {"component"}


class TestWithout:
    def test_only_that_fields_pin_is_cleared_and_the_rest_kept(self):
        settings = _settings()
        audio, _meaning = ModelPins(settings).places()

        cleared = ModelPins(settings).without(audio)

        rows = {row.field: row for row in cleared.note_types[0].fields}
        assert (rows["Audio"].provider, rows["Audio"].model, rows["Audio"].voice) == (
            "",
            "",
            "",
        )
        assert rows["Audio"].type == "tts"
        assert rows["Meaning"].model == "qwen3-4b"
        assert rows["Meaning"].prompt == "Explain {{Word}}"

    def test_the_settings_it_was_given_are_left_as_they_were(self):
        settings = _settings()
        audio, _meaning = ModelPins(settings).places()

        ModelPins(settings).without(audio)

        assert settings.note_types[0].fields[0].model == "kokoro-82m"
