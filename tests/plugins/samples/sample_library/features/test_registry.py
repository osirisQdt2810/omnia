"""Registering a sample feature: ``features/registry`` (ADR-040)."""

from __future__ import annotations

import pytest

from omnia.core.registry import COMPONENT_REGISTRY
from omnia.plugins.samples.sample_library.features import registry
from omnia.plugins.samples.sample_library.features.registry import (
    register_sample_feature,
    registered_sample_features,
)
from tests.plugins.samples.sample_library.features.feature_fakes import Echo


@pytest.fixture
def empty(monkeypatch):
    monkeypatch.setattr(registry, "SAMPLE_FEATURE_REGISTRY", {})


class TestRegister:
    def test_records_the_class_and_stamps_its_id(self, empty):
        class Mine(Echo):
            pass

        assert register_sample_feature("mine")(Mine) is Mine
        assert Mine.id == "mine"
        assert registered_sample_features() == {"mine": Mine}

    def test_registering_the_same_class_again_is_harmless(self, empty):
        class Mine(Echo):
            pass

        register_sample_feature("mine")(Mine)
        register_sample_feature("mine")(Mine)
        assert list(registered_sample_features()) == ["mine"]

    def test_another_class_under_a_taken_id_is_refused(self, empty):
        class One(Echo):
            pass

        class Two(Echo):
            pass

        register_sample_feature("mine")(One)
        with pytest.raises(ValueError, match="Duplicate"):
            register_sample_feature("mine")(Two)

    def test_a_plugins_id_is_refused(self, empty, monkeypatch):
        monkeypatch.setitem(COMPONENT_REGISTRY, "taken", object)
        with pytest.raises(ValueError, match="plugin"):
            register_sample_feature("taken")(Echo)

    @pytest.mark.parametrize("bad", ["", "bottom_bar"])
    def test_an_empty_or_reserved_id_is_refused(self, bad):
        with pytest.raises(ValueError):
            register_sample_feature(bad)


class TestTheShippedRegistry:
    def test_no_sample_feature_shares_an_id_with_a_plugin(self):
        import omnia.plugins  # noqa: F401 - registers every plugin and sample feature

        shared = set(registered_sample_features()) & set(COMPONENT_REGISTRY)
        assert shared == set()
        assert "thread_view" in registered_sample_features()
