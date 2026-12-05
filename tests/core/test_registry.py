"""Tests for the feature-plugin registry."""

from __future__ import annotations

import pytest

from omnia.core import registry
from omnia.core.plugin import FeaturePlugin


@pytest.fixture(autouse=True)
def clean_registry():
    """Isolate each test from the global registry."""
    snapshot = dict(registry.COMPONENT_REGISTRY)
    registry.COMPONENT_REGISTRY.clear()
    yield
    registry.COMPONENT_REGISTRY.clear()
    registry.COMPONENT_REGISTRY.update(snapshot)


class TestRegistry:
    def test_register_stamps_id_and_records_class(self):
        @registry.register("demo")
        class Demo(FeaturePlugin):
            pass

        assert Demo.id == "demo"
        assert registry.get_registered()["demo"] is Demo

    def test_register_rejects_empty_id(self):
        with pytest.raises(ValueError):
            registry.register("")

    def test_register_refuses_a_core_seams_namespace(self):
        # The bottom bar routes its own pycmd messages under this name (ADR-038).
        from omnia.core.reviewer.bottom_bar import NAMESPACE

        assert NAMESPACE in registry.RESERVED_IDS
        with pytest.raises(ValueError, match="Reserved"):
            registry.register(NAMESPACE)
        assert NAMESPACE not in registry.COMPONENT_REGISTRY

    def test_register_refuses_the_voice_input_namespace(self):
        # Voice input routes a page's declarations under this name.
        from omnia.core.reviewer.voice_input import NAMESPACE

        with pytest.raises(ValueError, match="Reserved"):
            registry.register(NAMESPACE)

    def test_register_rejects_duplicate_id(self):
        @registry.register("dup")
        class A(FeaturePlugin):
            pass

        with pytest.raises(ValueError):

            @registry.register("dup")
            class B(FeaturePlugin):
                pass

    def test_get_registered_returns_a_copy(self):
        @registry.register("x")
        class X(FeaturePlugin):
            pass

        snapshot = registry.get_registered()
        snapshot.clear()
        assert "x" in registry.COMPONENT_REGISTRY
