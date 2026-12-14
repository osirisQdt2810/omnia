"""Tests for the reviewers registered by chain id (:class:`SourceRegistry`)."""

from __future__ import annotations

import pytest
from review_gate.sources.base import ReviewSource
from review_gate.sources.hosted.base import HostedBotSource
from review_gate.sources.models.base import ModelSource
from review_gate.sources.registry import REGISTRY, SourceRegistry
from review_gate.verdict.outcome import APPROVE, Outcome


class TestTheRegistry:
    def test_every_builtin_reviewer_is_discovered(self):
        assert set(REGISTRY.ids()) == {
            "cubic",
            "coderabbit",
            "claude",
            "openrouter",
            "groq",
            "gemini",
            "off",
        }

    def test_the_kinds_follow_the_hierarchy(self):
        assert set(REGISTRY.of_kind(HostedBotSource)) == {
            "cubic",
            "coderabbit",
            "claude",
        }
        assert set(REGISTRY.of_kind(ModelSource)) == {"openrouter", "groq", "gemini"}
        assert set(REGISTRY.relay()) == {"openrouter", "groq", "gemini"}

    def test_a_new_reviewer_is_one_registered_subclass(self):
        registry = SourceRegistry()

        @registry.register
        class Echo(ReviewSource):
            NAME = "echo"

            def fetch(self):
                return "raw"

            def parse(self, raw):
                return []

            def conclude(self, raw, findings):
                return Outcome(APPROVE, f"echoed {raw}")

        assert registry._classes["echo"] is Echo
        assert Echo()().reason == "echoed raw"

    def test_two_classes_cannot_claim_one_id(self):
        registry = SourceRegistry()

        class First(ReviewSource):
            NAME = "dup"

        class Second(ReviewSource):
            NAME = "dup"

        registry.register(First)  # type: ignore[type-abstract]
        with pytest.raises(ValueError, match="two sources claim 'dup'"):
            registry.register(Second)  # type: ignore[type-abstract]
