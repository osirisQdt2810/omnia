"""Per-feature AI presets: the value objects and the stored section they are read from."""

from __future__ import annotations

import logging

import pytest

from omnia.core import registry
from omnia.core.intelligence.providers.presets import (
    AI_KINDS,
    AUTO_VOICES,
    AIChoice,
    AINeed,
    AIPreset,
    AIPresetBook,
    ModelPlace,
)
from omnia.core.language.i18n import Text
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

    def test_it_is_placed_nowhere_in_particular_unless_it_says(self):
        need = AINeed("text", "a")
        bound = AINeed("text", "a", requires="feedback")

        assert (need.after, need.requires) == ("", "")
        assert (bound.after, bound.requires) == ("", "feedback")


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


class TestAChoicesMode:
    """Where an endpoint runs the model (ADR-067): optional, additive, stored only when said."""

    def test_it_round_trips_with_its_mode(self):
        choice = AIChoice("custom:gpu", "qwen3", "gpu")

        assert choice.to_raw() == {
            "provider": "custom:gpu",
            "model": "qwen3",
            "mode": "gpu",
        }
        assert AIChoice.from_raw(choice.to_raw()) == choice

    def test_an_older_choice_without_a_mode_reads_as_it_did(self):
        choice = AIChoice.from_raw({"provider": "custom:gpu", "model": "qwen3"})

        assert choice == AIChoice("custom:gpu", "qwen3")
        assert choice.to_raw() == {"provider": "custom:gpu", "model": "qwen3"}

    @pytest.mark.parametrize("mode", ["tpu", 3, None, " "])
    def test_a_mode_this_build_does_not_know_reads_as_not_said(self, mode):
        raw = {"provider": "custom:gpu", "model": "q", "mode": mode}

        assert AIChoice.from_raw(raw) == AIChoice("custom:gpu", "q")

    def test_a_choice_without_a_mode_drops_the_stored_one(self):
        raw = {"f": {"text": {"provider": "custom:gpu", "model": "q", "mode": "gpu"}}}

        written = AIPresetBook(raw).with_choice(
            "f", "text", AIChoice("custom:gpu", "r")
        )

        assert written["f"]["text"] == {"provider": "custom:gpu", "model": "r"}

    def test_a_new_mode_replaces_the_stored_one(self):
        raw = {"f": {"text": {"provider": "custom:gpu", "model": "q", "mode": "gpu"}}}

        written = AIPresetBook(raw).with_choice(
            "f", "text", AIChoice("custom:gpu", "q", "cpu")
        )

        assert written["f"]["text"]["mode"] == "cpu"


class TestASoundChoicesVoice:
    """Sound is Provider → Model → Voice: a choice keeps its voice, stored only when said."""

    def test_it_round_trips_with_its_voice(self):
        choice = AIChoice("custom:gpu", "kokoro-82m", "gpu", "af_heart")

        assert choice.to_raw() == {
            "provider": "custom:gpu",
            "model": "kokoro-82m",
            "mode": "gpu",
            "voice": "af_heart",
        }
        assert AIChoice.from_raw(choice.to_raw()) == choice

    def test_a_choice_without_a_voice_stores_none(self):
        assert AIChoice("edge_tts", "").to_raw() == {
            "provider": "edge_tts",
            "model": "",
        }

    @pytest.mark.parametrize("voice", [3, None, " "])
    def test_a_voice_that_is_not_text_reads_as_not_said(self, voice):
        raw = {"provider": "edge_tts", "model": "", "voice": voice}

        assert AIChoice.from_raw(raw) == AIChoice("edge_tts", "")

    def test_a_choice_without_a_voice_drops_the_stored_one(self):
        raw = {"f": {"tts": {"provider": "openai", "model": "m", "voice": "alloy"}}}

        written = AIPresetBook(raw).with_choice("f", "tts", AIChoice("openai", "n"))

        assert written["f"]["tts"] == {"provider": "openai", "model": "n"}


class TestAutoDetectIsAVoice:
    """Auto-detect is a sound choice's voice, never its provider (ADR-010, ADR-024)."""

    def test_it_is_stored_as_the_voice_of_any_provider(self):
        choice = AIChoice("edge_tts", "", voice=AUTO_VOICES)

        assert choice.auto_voice
        assert choice.to_raw()["voice"] == AUTO_VOICES
        assert AIChoice.from_raw(choice.to_raw()) == choice

    def test_an_older_auto_detect_provider_reads_as_omnias_default_with_that_voice(
        self,
    ):
        raw = {"provider": AUTO_VOICES, "model": ""}

        assert AIChoice.from_raw(raw) == AIChoice(voice=AUTO_VOICES)
        assert AIPreset.from_raw({"tts": raw}).choice("tts").provider == ""

    def test_reading_it_never_writes_it_back(self):
        raw = {"f": {"tts": {"provider": AUTO_VOICES, "model": ""}}}
        book = AIPresetBook(raw)

        book.preset("f")

        assert raw == {"f": {"tts": {"provider": AUTO_VOICES, "model": ""}}}

    def test_a_new_choice_over_it_starts_clean(self):
        raw = {"f": {"tts": {"provider": AUTO_VOICES, "model": ""}}}

        written = AIPresetBook(raw).with_choice("f", "tts", AIChoice("edge_tts", ""))

        assert written["f"]["tts"] == {"provider": "edge_tts", "model": ""}


class TestTheTranslationKind:
    """``translate`` (ADR-176, additive under ADR-010): kept by a build that does not know it."""

    def test_a_feature_can_declare_it_and_its_choice_round_trips(self):
        need = AINeed("translate", Text("Translates.", "Dịch."), after="instructions")
        choice = AIChoice("custom:gpu", "hy-mt1.5-7b", "gpu")

        raw = AIPresetBook({}).with_choice("translate", need.kind, choice)

        assert AIPresetBook(raw).preset("translate").choice("translate") == choice


class TestTheSentenceEmbeddingKind:
    """``embeddings`` (ADR-034, additive under ADR-010): a kind like any other."""

    def test_it_is_a_kind_a_feature_can_declare(self):
        need = AINeed("embeddings", Text("Checks.", "Kiểm tra."), requires="meaning")

        assert "embeddings" in AI_KINDS
        assert (need.kind, need.requires) == ("embeddings", "meaning")

    def test_its_choice_round_trips_with_its_mode(self):
        raw = {
            "f": {"embeddings": {"provider": "custom:gpu", "model": "m", "mode": "gpu"}}
        }

        written = AIPresetBook(raw).with_choice("f", "text", AIChoice("gemini", "x"))

        assert AIPresetBook(written).preset("f").choice("embeddings") == AIChoice(
            "custom:gpu", "m", "gpu"
        )

    def test_a_build_that_writes_another_kind_keeps_it_as_stored(self):
        # An older build's form writes only the kinds it knows: the new one rides along.
        raw = {"f": {"embeddings": {"provider": "custom:gpu", "model": "m"}}}

        written = AIPresetBook(raw).with_choice("f", "stt", AIChoice("openai", "w"))

        assert written["f"]["embeddings"] == {"provider": "custom:gpu", "model": "m"}


class TestModelPlace:
    def test_it_is_a_value_with_its_two_fall_backs(self):
        place = ModelPlace(
            "preset",
            "voice_answer",
            "stt",
            "stt",
            AIChoice("custom:gpu", "w"),
            Text("Voice Answer · Speech", "Voice Answer · Giọng nói"),
            ModelPlace.TO_DEFAULT,
        )

        assert place == ModelPlace(
            "preset",
            "voice_answer",
            "stt",
            "stt",
            AIChoice("custom:gpu", "w"),
            Text("Voice Answer · Speech", "Voice Answer · Giọng nói"),
            ModelPlace.TO_DEFAULT,
        )
        assert str(ModelPlace.TO_DEFAULT) == "Omnia’s default"
        assert ModelPlace.TO_NOT_SET.vi == "(chưa đặt)"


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

    def test_its_choices_cannot_be_changed_after_it_is_made(self):
        source = {"text": AIChoice("gemini", "")}
        preset = AIPreset(source)

        source["image"] = AIChoice("openai", "")
        with pytest.raises(TypeError):
            preset.choices["text"] = AIChoice()  # type: ignore[index]

        assert set(preset.choices) == {"text"}
        assert preset == AIPreset({"text": AIChoice("gemini", "")})

    def test_a_caller_pin_wins_as_a_pair(self):
        # A field pinned to a provider keeps that provider's model, never the preset's.
        preset = AIPreset({"text": AIChoice("gemini", "flash")})

        assert preset.request("text", provider="openai") == AIChoice("openai", "")
        assert preset.request("text", model="gpt-4o") == AIChoice("", "gpt-4o")

    def test_a_pins_mode_goes_with_it(self):
        preset = AIPreset({"stt": AIChoice("custom:gpu", "w", "gpu")})

        assert preset.request("stt", "custom:gpu", "v", "cpu") == AIChoice(
            "custom:gpu", "v", "cpu"
        )
        assert preset.request("stt", "custom:gpu", "v", "tpu") == AIChoice(
            "custom:gpu", "v"
        )


class TestAIPresetBook:
    def test_it_reads_one_features_choices(self):
        book = AIPresetBook({"phrase_check": {"text": {"provider": "gemini"}}})

        assert book.preset("phrase_check").choice("text") == AIChoice("gemini", "")
        assert book.preset("voice_answer") == AIPreset()

    @pytest.mark.parametrize("raw", [None, "x", [1]])
    def test_a_section_that_is_not_a_table_holds_nothing(self, raw):
        assert AIPresetBook(raw).preset("phrase_check") == AIPreset()

    def test_a_write_keeps_every_other_feature_and_kind(self):
        raw = {
            "phrase_check": {
                "text": {"provider": "openai", "model": "gpt"},
                "embedding": {"provider": "local"},
            },
            "a_newer_feature": {"text": {"provider": "x"}},
        }

        written = AIPresetBook(raw).with_choice(
            "phrase_check", "text", AIChoice("gemini", "flash")
        )

        assert written["phrase_check"]["embedding"] == {"provider": "local"}
        assert written["a_newer_feature"] == {"text": {"provider": "x"}}

    def test_a_kinds_unknown_keys_stay_while_the_provider_does(self):
        raw = {"phrase_check": {"text": {"provider": "openai", "temperature": 0.2}}}

        written = AIPresetBook(raw).with_choice(
            "phrase_check", "text", AIChoice("openai", "gpt-4o")
        )

        assert written["phrase_check"]["text"] == {
            "provider": "openai",
            "model": "gpt-4o",
            "temperature": 0.2,
        }

    def test_a_new_provider_starts_clean(self):
        # A key written for one provider means nothing to another.
        raw = {"phrase_check": {"text": {"provider": "openai", "temperature": 0.2}}}

        written = AIPresetBook(raw).with_choice(
            "phrase_check", "text", AIChoice("gemini", "flash")
        )

        assert written["phrase_check"]["text"] == {
            "provider": "gemini",
            "model": "flash",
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


@pytest.fixture
def checker():
    """A registered plugin that does text work and once had a ``model`` setting of its own."""
    snapshot = dict(registry.COMPONENT_REGISTRY)
    registry.COMPONENT_REGISTRY.clear()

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
    registry.COMPONENT_REGISTRY.clear()
    registry.COMPONENT_REGISTRY.update(snapshot)


@pytest.fixture
def repo(config_dir):
    from omnia.core.components.config import ConfigLoader, ConfigRepository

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

    def test_a_broken_hook_is_logged_once_per_plugin(self, checker, repo, caplog):
        with caplog.at_level(logging.ERROR):
            for _ in range(3):
                repo.ai_preset("broken")

        assert caplog.text.count("broken: could not read its older AI setting") == 1

    def test_only_kind_to_choice_entries_are_taken_from_a_hook(self, checker, repo):
        @registry.register("sloppy")
        class Sloppy(checker):
            @classmethod
            def legacy_ai_choices(cls, section, active):
                return {
                    "text": "gpt-4o",
                    "image": AIChoice("gemini", "imagen"),
                    3: AIChoice("x", ""),
                }

        assert repo.ai_preset("sloppy").choices == {
            "image": AIChoice("gemini", "imagen")
        }

    def test_reading_a_preset_copies_nothing(self, checker, repo, monkeypatch):
        # A provider hub asks once per generation; nothing on that path writes.
        import omnia.core.intelligence.providers.presets as presets_module
        from omnia.core.components.config.repository import facade as repository_module

        repo.update_section("checker", {"model": "gpt-4o"})
        repo.set_ai_choice("checker", "text", AIChoice("gemini", ""))

        def no_copy(_value):
            raise AssertionError("copied on a read")

        monkeypatch.setattr(repository_module, "deepcopy", no_copy)
        monkeypatch.setattr(presets_module, "deepcopy", no_copy)

        assert repo.ai_preset("checker").choice("text") == AIChoice("gemini", "")

    def test_an_unregistered_plugin_has_only_what_is_stored(self, checker, repo):
        repo.update_section("ai_presets", {"gone": {"text": {"provider": "gemini"}}})

        assert repo.ai_preset("gone").choice("text") == AIChoice("gemini", "")

    def test_a_plugins_hub_reads_it(self, checker, repo):
        from omnia.core.intelligence.providers import ProviderHub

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
