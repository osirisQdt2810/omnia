"""Tests for the plugin: the service it publishes, and what a clipper is answered with."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from omnia.core.components import services
from omnia.core.intelligence.providers.presets import AIChoice
from omnia.core.intelligence.providers.translate import (
    Translation,
    TranslationProvider,
)
from omnia.core.registry import registered_features
from omnia.plugins.intelligence.translate import TRANSLATE_SERVICE, TranslatePlugin
from omnia.plugins.intelligence.translate.config import TranslateSettings


class _Provider(TranslationProvider):
    def __init__(self) -> None:
        self.asked: list[tuple[str, str, str]] = []

    def translate(self, text, target, source="", *, instructions=""):
        self.asked.append((text, target, instructions))
        return Translation("Xin chào", "English")


@pytest.fixture
def provider() -> _Provider:
    return _Provider()


@pytest.fixture
def plugin(provider, tmp_path):
    """Translate switched on, and off again after the test."""
    ctx = SimpleNamespace(
        providers=SimpleNamespace(
            translator=lambda: provider, preset_choice=lambda _kind: AIChoice()
        ),
        config=SimpleNamespace(
            feature_settings=lambda _id: TranslateSettings(instructions="be brief")
        ),
        paths=SimpleNamespace(user_files_dir=tmp_path),
    )
    plugin = TranslatePlugin()
    plugin.on_enable(ctx)
    yield plugin
    plugin.on_disable(ctx)


class TestTheService:
    def test_it_answers_with_the_contracts_keys(self, plugin, provider, tmp_path):
        answer = services.lookup(TRANSLATE_SERVICE)(" Hello ", "Vietnamese", False)

        assert answer == {
            "text": "Hello",
            "translation": "Xin chào",
            "target": "Vietnamese",
            "source": "English",
        }
        assert provider.asked == [("Hello", "Vietnamese", "be brief")]
        assert (tmp_path / ".translate_cache.json").is_file()

    @pytest.mark.parametrize(
        ("asked", "target"),
        [("", "Vietnamese"), ("fr", "French"), ("Swahili", "Swahili")],
    )
    def test_the_language_asked_for(self, plugin, provider, asked, target):
        assert services.lookup(TRANSLATE_SERVICE)("Hi", asked)["target"] == target
        assert provider.asked[0][1] == target

    def test_switched_off_it_is_not_there(self, plugin):
        plugin.on_disable(None)

        assert services.lookup(TRANSLATE_SERVICE) is None


class TestItsPlace:
    def test_it_is_an_ai_feature_right_after_phrase_check_and_off_by_default(self):
        features = sorted(
            (cls for cls in registered_features().values() if cls.group == "AI"),
            key=lambda cls: cls.order,
        )
        ids = [cls.id for cls in features]

        assert ids.index("translate") == ids.index("phrase_check") + 1
        assert TranslatePlugin.enabled_by_default is False

    def test_its_form_offers_the_instructions_alone(self):
        assert [field.key for field in TranslatePlugin().config_schema()] == [
            "instructions"
        ]
