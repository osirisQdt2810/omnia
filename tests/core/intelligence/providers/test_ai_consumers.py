"""Omnia's own AI consumers get a Per feature choice like a plugin (ADR-048).

The Assistant is not a plugin, yet its provider choice must be stored, synced, merged and
resolved exactly like one: through the same section, the same repository write and the same
hub cache. These tests pin each of those joins, plus the reservation that keeps a plugin from
ever claiming the same id.
"""

from __future__ import annotations

import pytest

from omnia.core import registry
from omnia.core.components.config import ConfigLoader, ConfigRepository
from omnia.core.intelligence.providers import ProviderHub
from omnia.core.intelligence.providers.presets import (
    AI_KINDS,
    OMNIA_AI_CONSUMERS,
    AIChoice,
    AIConsumer,
    AINeed,
)
from omnia.core.manager import PluginManager
from omnia.core.plugin import AddonPaths, FeaturePlugin


@pytest.fixture(autouse=True)
def clean_registry():
    snapshot = dict(registry.COMPONENT_REGISTRY)
    registry.COMPONENT_REGISTRY.clear()
    yield
    registry.COMPONENT_REGISTRY.clear()
    registry.COMPONENT_REGISTRY.update(snapshot)


@pytest.fixture
def repo(config_dir):
    return ConfigRepository(ConfigLoader(config_dir))


@pytest.fixture
def manager(repo, tmp_path):
    hub = ProviderHub(config=repo)
    paths = AddonPaths(tmp_path, tmp_path / "web", tmp_path / "uf")
    return PluginManager(repo, paths, providers=hub), hub


class TestTheConsumerTable:
    def test_the_assistant_is_the_one_consumer_and_needs_text_and_speech(self):
        [assistant] = OMNIA_AI_CONSUMERS
        assert assistant.id == "assistant"
        assert assistant.guide == "assistant"
        assert [need.kind for need in assistant.needs] == ["text", "stt"]

    def test_every_consumer_id_is_reserved_and_unique(self):
        ids = [consumer.id for consumer in OMNIA_AI_CONSUMERS]
        assert len(ids) == len(set(ids))
        assert set(ids) <= registry.RESERVED_IDS

    def test_every_need_is_a_known_kind_with_both_languages(self):
        for consumer in OMNIA_AI_CONSUMERS:
            assert consumer.name.vi  # type: ignore[attr-defined]
            for need in consumer.needs:
                assert need.kind in AI_KINDS
                assert need.purpose.vi  # type: ignore[attr-defined]

    def test_find_answers_a_consumer_or_none(self):
        assert AIConsumer.find("assistant") is OMNIA_AI_CONSUMERS[0]
        assert AIConsumer.find("smart_notes") is None
        assert AIConsumer.find("") is None


class TestAPluginCannotTakeAConsumersId:
    def test_registering_as_the_assistant_is_refused(self):
        with pytest.raises(ValueError, match="Reserved"):

            @registry.register("assistant")
            class Impostor(FeaturePlugin):
                ai_needs = (AINeed("text", "Writes."),)

        assert "assistant" not in registry.COMPONENT_REGISTRY


class TestTheRepositoryStoresAConsumersChoice:
    def test_a_choice_is_stored_under_the_consumer_id(self, repo):
        repo.set_ai_choice("assistant", "text", AIChoice("custom:home", "qwen"))

        assert repo.raw_section("ai_presets")["assistant"] == {
            "text": {"provider": "custom:home", "model": "qwen"}
        }
        assert repo.stored_ai_preset("assistant").choice("text") == AIChoice(
            "custom:home", "qwen"
        )
        assert repo.ai_preset("assistant").choice("text") == AIChoice(
            "custom:home", "qwen"
        )

    def test_the_write_merges_onto_what_another_device_stored(self, repo):
        repo.update_section(
            "ai_presets",
            {
                "newer_feature": {"text": {"provider": "x", "model": "y"}},
                "assistant": {"embedding": {"provider": "local", "model": ""}},
            },
        )

        repo.set_ai_choice("assistant", "text", AIChoice("gemini", ""))

        stored = repo.raw_section("ai_presets")
        assert stored["newer_feature"] == {"text": {"provider": "x", "model": "y"}}
        assert stored["assistant"]["embedding"] == {"provider": "local", "model": ""}
        assert stored["assistant"]["text"] == {"provider": "gemini", "model": ""}

    def test_a_blank_choice_is_stored_too(self, repo):
        repo.set_ai_choice("assistant", "text", AIChoice("gemini", "flash"))
        repo.set_ai_choice("assistant", "text", AIChoice())

        assert repo.raw_section("ai_presets")["assistant"]["text"] == {
            "provider": "",
            "model": "",
        }

    def test_a_kind_the_consumer_does_not_need_is_refused(self, repo):
        with pytest.raises(ValueError):
            repo.set_ai_choice("assistant", "image", AIChoice("gemini", ""))

        assert repo.raw_section("ai_presets") == {}

    def test_nothing_is_stored_by_default(self, repo):
        assert repo.ai_preset("assistant").choice("text") == AIChoice()


class TestProviderView:
    def test_the_view_follows_the_consumers_choice(self, manager, repo):
        mgr, _hub = manager
        repo.set_ai_choice("assistant", "text", AIChoice("gemini", "flash"))

        assert mgr.provider_view("assistant").preset_choice("text") == AIChoice(
            "gemini", "flash"
        )

    def test_the_view_shares_the_one_hub_cache(self, manager):
        mgr, hub = manager

        view = mgr.provider_view("assistant")

        assert view._cache is hub._cache

    def test_a_plugin_id_gives_that_plugins_view(self, manager, repo):
        @registry.register("writer")
        class Writer(FeaturePlugin):
            ai_needs = (AINeed("text", "Writes."),)

        mgr, hub = manager
        repo.set_ai_choice("writer", "text", AIChoice("gemini", "pro"))

        view = mgr.provider_view("writer")

        assert view.preset_choice("text") == AIChoice("gemini", "pro")
        assert view._cache is hub._cache

    def test_an_unknown_id_is_refused(self, manager):
        mgr, _hub = manager

        with pytest.raises(KeyError):
            mgr.provider_view("asistant")
