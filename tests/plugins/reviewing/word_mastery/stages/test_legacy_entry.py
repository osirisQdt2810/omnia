"""An entry stored before ADR-091, read as today's (one way only)."""

from __future__ import annotations

from omnia.plugins.reviewing.word_mastery.stages.legacy_entry import LegacyEntry

#: AnkiVocabulary's shipped block before 1.2.0.
_ANKIVOCABULARY = {
    "core_templates": ["word2mean", "mean2word"],
    "truth_templates": ["mean2word"],
    "relation_templates": ["wordweb"],
}
#: Interview Speaking's shipped block.
_INTERVIEW = {
    "core_templates": ["Order", "Shadow", "Run"],
    "truth_templates": ["Ask"],
    "relation_templates": [],
    "answer_field": "Answer",
    "answer_mode": "say",
    "cue_field": "Cue",
    "cue_phrases_field": "KeyPhrases",
    "choices_field": "Options",
    "group_field": "Section",
    "distinct_field": "Topic",
    "overlay": True,
    "overlay_templates": {"Ask": True, "Order": False, "Shadow": False, "Run": False},
}


class TestIsLegacy:
    def test_an_old_key_without_templates(self):
        assert LegacyEntry.is_legacy(_ANKIVOCABULARY)
        assert LegacyEntry.is_legacy({"answer_field": "Word"})

    def test_an_entry_with_templates_is_not_translated(self):
        assert not LegacyEntry.is_legacy({**_ANKIVOCABULARY, "templates": {}})
        assert not LegacyEntry.is_legacy({"enabled": True})


class TestTranslate:
    def test_ankivocabulary(self):
        new = LegacyEntry.translate(
            {"enabled": True, **_ANKIVOCABULARY},
            ["word2mean", "mean2word", "wordweb"],
            ["mean2word"],
        )
        assert new == {
            "enabled": True,
            "templates": {"wordweb": {"unlocks_after": "mean2word"}},
        }

    def test_interview_speaking(self):
        new = LegacyEntry.translate(_INTERVIEW, ["Ask", "Order", "Shadow", "Run"], [])
        assert new == {
            "templates": {
                "Ask": {
                    "answer_field": "Answer",
                    "answer_mode": "say",
                    "cue_phrases_field": "KeyPhrases",
                    "choices_field": "Options",
                    "group_field": "Section",
                    "distinct_field": "Topic",
                }
            }
        }

    def test_the_overlay_goes_to_core_and_truth_by_default(self):
        new = LegacyEntry.translate(
            {"answer_field": "Word", "relation_templates": ["Syn"]},
            ["Def", "Spell", "Syn"],
            ["Spell"],
        )
        assert set(new["templates"]) == {"Def", "Spell", "Syn"}
        assert new["templates"]["Def"] == {"answer_field": "Word"}
        assert new["templates"]["Syn"] == {"unlocks_after": "Spell"}

    def test_a_switched_off_overlay_carries_nothing(self):
        new = LegacyEntry.translate(
            {"answer_field": "Word", "overlay": False}, ["Def"], []
        )
        assert new == {"templates": {}}

    def test_unknown_keys_are_kept(self):
        new = LegacyEntry.translate(
            {"from_the_future": 1, "formats": ["choice"]}, [], []
        )
        assert new == {"from_the_future": 1, "templates": {}}
