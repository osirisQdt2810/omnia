"""Which features do AI work, of which kinds — what AI settings → Per feature lists (ADR-034)."""

from __future__ import annotations

import omnia.plugins  # noqa: F401  (registration side effect)
from omnia.core.i18n import Text
from omnia.core.registry import FEATURE_REGISTRY


class TestDeclaredAiNeeds:
    def test_the_ai_features_declare_their_kinds(self):
        declared = {
            plugin_id: [need.kind for need in cls.ai_needs]
            for plugin_id, cls in FEATURE_REGISTRY.items()
            if cls.ai_needs
        }

        assert declared == {
            "smart_notes": ["text", "image"],
            "phrase_check": ["text"],
            "voice_answer": ["stt", "text"],
        }

    def test_every_need_says_what_it_is_for_in_both_languages(self):
        for cls in FEATURE_REGISTRY.values():
            for need in cls.ai_needs:
                assert isinstance(need.purpose, Text) and need.purpose.vi, cls.id
