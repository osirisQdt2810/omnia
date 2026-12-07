"""The three hosted kinds: what starts with Anki, and what can be switched (ADR-063)."""

from __future__ import annotations

from omnia.core.components.sections import SectionFacility, SectionSetting
from omnia.core.plugin import Component, FeaturePlugin
from omnia.core.registry import COMPONENT_REGISTRY, register, registered_features


class _Config:
    def __init__(self, enabled: dict[str, bool]) -> None:
        self._enabled = enabled

    def is_enabled(self, component_id: str) -> bool:
        return self._enabled.get(component_id, False)


class _Feature(FeaturePlugin):
    id = "a_feature"


class TestStartsOn:
    def test_a_feature_starts_when_its_switch_is_on(self):
        assert _Feature.starts_on(_Config({"a_feature": True})) is True
        assert _Feature.starts_on(_Config({})) is False

    def test_a_setting_and_a_facility_always_start(self):
        stored_off = _Config({"x": False})

        assert SectionSetting.starts_on(stored_off) is True
        assert SectionFacility.starts_on(stored_off) is True


class TestSwitchable:
    def test_only_a_feature_is_switchable(self):
        assert FeaturePlugin.switchable is True
        assert Component.switchable is False
        assert SectionSetting.switchable is False
        assert SectionFacility.switchable is False

    def test_the_card_attributes_belong_to_features_only(self):
        for attribute in ("tooltip", "enabled_by_default", "ai_needs"):
            assert hasattr(FeaturePlugin, attribute)
            assert not hasattr(SectionSetting, attribute), attribute
            assert not hasattr(SectionFacility, attribute), attribute


class TestOneRegistry:
    def test_registered_features_leaves_the_other_kinds_out(self):
        try:

            @register("test_kinds_setting")
            class _Setting(SectionSetting):
                pass

            @register("test_kinds_feature")
            class _Registered(FeaturePlugin):
                pass

            assert "test_kinds_setting" in COMPONENT_REGISTRY
            assert "test_kinds_setting" not in registered_features()
            assert registered_features()["test_kinds_feature"] is _Registered
        finally:
            COMPONENT_REGISTRY.pop("test_kinds_setting", None)
            COMPONENT_REGISTRY.pop("test_kinds_feature", None)
