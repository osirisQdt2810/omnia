"""Per-feature AI presets: the value objects and the stored section they are read from."""

from __future__ import annotations

import logging

import pytest

from omnia.core import registry
from omnia.core.ai_presets import (
    AI_KINDS,
    LEGACY_FIELD_NOTE,
    AIChoice,
    AINeed,
    AIPreset,
    AIPresetBook,
)
from omnia.core.i18n import Text
from omnia.core.plugin import FeaturePlugin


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


@pytest.fixture
def checker():
    """A registered plugin that does text work and once had a ``model`` setting of its own."""
    snapshot = dict(registry.FEATURE_REGISTRY)
    registry.FEATURE_REGISTRY.clear()

    @registry.register("checker")
    class Checker(FeaturePlugin):
        ai_needs = (AINeed("text", Text("Checks.", "Kiểm tra.")),)

        @classmethod
        def legacy_ai_choices(cls, section, active):
            model = str(section.get("model") or "")
            return {"text": AIChoice(active["text"], model)} if model else {}

        def on_enable(self, ctx):
            pass

        def on_disable(self, ctx):
            pass

    @registry.register("broken")
    class Broken(Checker):
        @classmethod
        def legacy_ai_choices(cls, section, active):
            raise RuntimeError("cannot read its own section")

    yield Checker
    registry.FEATURE_REGISTRY.clear()
    registry.FEATURE_REGISTRY.update(snapshot)


@pytest.fixture
def repo(config_dir):
    from omnia.core.config import ConfigLoader, ConfigRepository

    return ConfigRepository(ConfigLoader(config_dir))


class TestTheRepositoryReadsPresets:
    def test_nothing_stored_and_no_older_setting_is_omnias_default(self, checker, repo):
        assert repo.ai_preset("checker").choice("text") == AIChoice()

    def test_an_older_setting_is_translated_on_read(self, checker, repo):
        repo.update_section("checker", {"model": "gpt-4o"})

        active = repo.llm_settings().provider
        assert repo.ai_preset("checker").choice("text") == AIChoice(active, "gpt-4o")

    def test_the_translation_is_never_written_back(self, checker, repo):
        repo.update_section("checker", {"model": "gpt-4o"})

        repo.ai_preset("checker")

        assert repo.raw_section("ai_presets") == {}
        assert repo.raw_section("checker") == {"model": "gpt-4o"}
        assert repo.stored_ai_preset("checker") == AIPreset()

    def test_a_stored_blank_beats_the_older_setting(self, checker, repo):
        repo.update_section("checker", {"model": "gpt-4o"})

        repo.set_ai_choice("checker", "text", AIChoice())

        assert repo.ai_preset("checker").choice("text") == AIChoice()

    def test_an_unreadable_stored_entry_leaves_the_older_setting_in_charge(
        self, checker, repo
    ):
        repo.update_section("checker", {"model": "gpt-4o"})
        repo.update_section("ai_presets", {"checker": "junk"})

        assert repo.ai_preset("checker").choice("text").model == "gpt-4o"

    def test_a_hook_that_raises_is_logged_and_ignored(self, checker, repo, caplog):
        with caplog.at_level(logging.ERROR):
            preset = repo.ai_preset("broken")

        assert preset == AIPreset()
        assert "broken: could not read its older AI setting" in caplog.text

    def test_an_unregistered_plugin_has_only_what_is_stored(self, checker, repo):
        repo.update_section("ai_presets", {"gone": {"text": {"provider": "gemini"}}})

        assert repo.ai_preset("gone").choice("text") == AIChoice("gemini", "")

    def test_a_plugins_hub_reads_it(self, checker, repo):
        from omnia.core.providers import ProviderHub

        repo.set_ai_choice("checker", "text", AIChoice("gemini", "flash"))

        view = ProviderHub(config=repo).for_plugin("checker")

        assert view.preset_choice("text") == AIChoice("gemini", "flash")


class TestTheRepositoryWritesPresets:
    def test_a_choice_is_stored_in_the_synced_features_section(self, checker, repo):
        repo.set_ai_choice("checker", "text", AIChoice("gemini", "flash"))

        assert repo._file_for("ai_presets") == "features.toml"
        assert repo.raw_section("ai_presets") == {
            "checker": {"text": {"provider": "gemini", "model": "flash"}}
        }

    def test_a_write_keeps_what_another_device_stored(self, checker, repo):
        repo.update_section(
            "ai_presets",
            {
                "newer_feature": {"text": {"provider": "x", "model": "y"}},
                "checker": {"embedding": {"provider": "local", "model": ""}},
            },
        )

        repo.set_ai_choice("checker", "text", AIChoice("gemini", ""))

        stored = repo.raw_section("ai_presets")
        assert stored["newer_feature"] == {"text": {"provider": "x", "model": "y"}}
        assert stored["checker"]["embedding"] == {"provider": "local", "model": ""}
        assert stored["checker"]["text"] == {"provider": "gemini", "model": ""}

    @pytest.mark.parametrize(
        ("plugin_id", "kind"), [("gone", "text"), ("checker", "stt")]
    )
    def test_a_choice_nothing_would_read_is_refused(
        self, checker, repo, plugin_id, kind
    ):
        with pytest.raises(ValueError):
            repo.set_ai_choice(plugin_id, kind, AIChoice("gemini", ""))

        assert repo.raw_section("ai_presets") == {}
