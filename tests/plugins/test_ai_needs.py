"""Which features do AI work, of which kinds, and where each model sits on its form (ADR-034)."""

from __future__ import annotations

import omnia.plugins  # noqa: F401  (registration side effect)
from omnia.core.language.i18n import Text
from omnia.core.registry import registered_features


class TestDeclaredAiNeeds:
    def test_the_ai_features_declare_their_kinds(self):
        declared = {
            plugin_id: [need.kind for need in cls.ai_needs]
            for plugin_id, cls in registered_features().items()
            if cls.ai_needs
        }

        assert declared == {
            "smart_notes": ["text", "image", "tts"],
            "phrase_check": ["text"],
            "translate": ["translate"],
            "voice_answer": ["stt", "text", "embeddings", "tts"],
        }

    def test_every_need_says_what_it_is_for_in_both_languages(self):
        for cls in registered_features().values():
            for need in cls.ai_needs:
                assert isinstance(need.purpose, Text) and need.purpose.vi, cls.id

    def test_each_need_on_a_settings_form_is_placed_beside_a_field_it_has(self):
        # A key spelt wrong would drop the model row to the end of the form, away from the
        # setting that uses it; a `requires` that is not a switch would never hide it.
        for cls in registered_features().values():
            plugin = cls()
            if not cls.ai_needs or plugin.has_custom_config_dialog():
                continue
            fields = {field.key: field for field in plugin.config_schema()}
            for need in cls.ai_needs:
                assert need.before or need.after or need.requires, (cls.id, need.kind)
                for key in (need.before, need.after):
                    if key:
                        assert key in fields, (cls.id, key)
                if need.requires:
                    assert fields[need.requires].kind == "bool", (cls.id, need.requires)
