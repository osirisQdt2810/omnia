"""Per-feature AI presets: the value objects and the stored section they are read from."""

from __future__ import annotations

import pytest

from omnia.core.ai_presets import (
    AI_KINDS,
    LEGACY_FIELD_NOTE,
    AIChoice,
    AINeed,
    AIPreset,
    AIPresetBook,
)
from omnia.core.i18n import Text


class TestAINeed:
    @pytest.mark.parametrize("kind", AI_KINDS)
    def test_every_known_kind_is_accepted(self, kind):
        assert AINeed(kind, Text("x", "x")).kind == kind

    def test_an_unknown_kind_is_refused(self):
        # A typo would give the feature a card row that nothing ever reads.
        with pytest.raises(ValueError, match="sound"):
            AINeed("sound")

    def test_it_is_a_value(self):
        assert AINeed("text", "a") == AINeed("text", "a")


class TestAIChoice:
    def test_blank_is_omnias_default(self):
        assert AIChoice().inherits
        assert not AIChoice("gemini").inherits
        assert not AIChoice(model="tiny.en").inherits

    def test_it_round_trips_through_its_table(self):
        choice = AIChoice("gemini", "gemini-2.5-flash")

        assert AIChoice.from_raw(choice.to_raw()) == choice

    def test_missing_keys_read_as_empty_and_text_is_trimmed(self):
        assert AIChoice.from_raw({"provider": " openai "}) == AIChoice("openai", "")
        assert AIChoice.from_raw({}) == AIChoice()

    @pytest.mark.parametrize(
        "raw",
        ["gemini", None, 3, ["gemini"], {"provider": 1}, {"model": ["x"]}],
    )
    def test_anything_else_is_not_a_choice(self, raw):
        assert AIChoice.from_raw(raw) is None


class TestAIPreset:
    def test_a_kind_without_an_entry_is_omnias_default(self):
        assert AIPreset().choice("text") == AIChoice()

    def test_it_reads_each_kind_and_skips_what_it_cannot(self):
        preset = AIPreset.from_raw(
            {
                "text": {"provider": "gemini", "model": "flash"},
                "image": "not a table",
                "stt": {"provider": 3},
                "embedding": {"provider": "local"},  # a newer build's kind is kept
            }
        )

        assert preset.choice("text") == AIChoice("gemini", "flash")
        assert set(preset.choices) == {"text", "embedding"}

    @pytest.mark.parametrize("raw", [None, "x", ["text"], 4])
    def test_an_unreadable_entry_is_an_empty_preset(self, raw):
        assert AIPreset.from_raw(raw) == AIPreset()

    def test_a_stored_blank_beats_a_fallback_by_presence(self):
        # The learner picked Omnia's default over an older per-feature model on purpose.
        stored = AIPreset({"text": AIChoice()})
        legacy = AIPreset({"text": AIChoice("openai", "gpt-4o")})

        assert stored.over(legacy).choice("text") == AIChoice()

    def test_the_fallback_fills_only_the_kinds_without_an_entry(self):
        stored = AIPreset({"text": AIChoice("gemini", "flash")})
        legacy = AIPreset(
            {"text": AIChoice("openai", "gpt"), "stt": AIChoice("openai", "")}
        )

        merged = stored.over(legacy)

        assert merged.choice("text") == AIChoice("gemini", "flash")
        assert merged.choice("stt") == AIChoice("openai", "")

    def test_an_unpinned_request_gets_the_preset(self):
        preset = AIPreset({"text": AIChoice("gemini", "flash")})

        assert preset.request("text") == AIChoice("gemini", "flash")
        assert preset.request("image") == AIChoice()

    def test_a_caller_pin_wins_as_a_pair(self):
        # A field pinned to a provider keeps that provider's model, never the preset's.
        preset = AIPreset({"text": AIChoice("gemini", "flash")})

        assert preset.request("text", provider="openai") == AIChoice("openai", "")
        assert preset.request("text", model="gpt-4o") == AIChoice("", "gpt-4o")


class TestAIPresetBook:
    def test_it_reads_one_features_choices(self):
        book = AIPresetBook({"phrase_check": {"text": {"provider": "gemini"}}})

        assert book.preset("phrase_check").choice("text") == AIChoice("gemini", "")
        assert book.preset("voice_answer") == AIPreset()

    @pytest.mark.parametrize("raw", [None, "x", [1]])
    def test_a_section_that_is_not_a_table_holds_nothing(self, raw):
        assert AIPresetBook(raw).preset("phrase_check") == AIPreset()

    def test_a_write_keeps_every_other_feature_kind_and_key(self):
        raw = {
            "phrase_check": {
                "text": {"provider": "openai", "model": "gpt", "temperature": 0.2},
                "embedding": {"provider": "local"},
            },
            "a_newer_feature": {"text": {"provider": "x"}},
        }

        written = AIPresetBook(raw).with_choice(
            "phrase_check", "text", AIChoice("gemini", "flash")
        )

        assert written == {
            "phrase_check": {
                "text": {"provider": "gemini", "model": "flash", "temperature": 0.2},
                "embedding": {"provider": "local"},
            },
            "a_newer_feature": {"text": {"provider": "x"}},
        }

    def test_a_blank_choice_is_stored_not_removed(self):
        raw = {"phrase_check": {"text": {"provider": "openai", "model": "gpt"}}}

        written = AIPresetBook(raw).with_choice("phrase_check", "text", AIChoice())

        assert written["phrase_check"]["text"] == {"provider": "", "model": ""}

    def test_an_entry_that_is_not_a_table_is_replaced(self):
        written = AIPresetBook({"phrase_check": "junk"}).with_choice(
            "phrase_check", "text", AIChoice("gemini", "")
        )

        assert written == {
            "phrase_check": {"text": {"provider": "gemini", "model": ""}}
        }

    def test_writing_never_touches_what_it_was_built_from(self):
        raw = {"phrase_check": {"text": {"provider": "openai", "model": "gpt"}}}

        AIPresetBook(raw).with_choice("phrase_check", "text", AIChoice())

        assert raw["phrase_check"]["text"] == {"provider": "openai", "model": "gpt"}


class TestTheOlderSettingsNote:
    def test_it_names_the_window_in_both_languages(self):
        assert "AI settings → Per feature" in LEGACY_FIELD_NOTE
        assert "Cài đặt AI → Theo tính năng" in LEGACY_FIELD_NOTE.vi
