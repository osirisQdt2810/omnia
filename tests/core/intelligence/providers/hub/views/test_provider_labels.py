"""A provider is shown by its own name, with a quiet kind hint — never a source prefix (ADR-073)."""

from __future__ import annotations

from dataclasses import dataclass

import pytest

from omnia.core.intelligence.providers.hub.views import ProviderLabels
from omnia.core.intelligence.providers.llm.registry import LLM_REGISTRY
from omnia.core.intelligence.providers.stt import STT_REGISTRY
from omnia.core.intelligence.providers.tts import TTS_REGISTRY


@dataclass(frozen=True)
class _Kind:
    omnia_infer: bool = False
    this_computer: bool = False


class TestLabel:
    @pytest.mark.parametrize(
        ("registry", "name", "label"),
        [
            (STT_REGISTRY, "openai", "OpenAI"),
            (STT_REGISTRY, "openai_compatible", "OpenAI-compatible"),
            (STT_REGISTRY, "groq", "Groq"),
            (TTS_REGISTRY, "edge_tts", "Edge TTS"),
            (TTS_REGISTRY, "google_translate", "Google Translate"),
            (TTS_REGISTRY, "google_cloud", "Google Cloud TTS"),
            (LLM_REGISTRY, "gemini", "Gemini (AI Studio)"),
            (LLM_REGISTRY, "gemini_vertex", "Gemini (Vertex)"),
            (LLM_REGISTRY, "openrouter", "OpenRouter"),
        ],
    )
    def test_a_shipped_provider_shows_its_own_display_name(self, registry, name, label):
        assert ProviderLabels(registry).label(name) == label

    def test_every_shipped_provider_has_a_display_name(self):
        """A name with none falls back to its id, which is what a new provider forgets."""
        for registry in (LLM_REGISTRY, TTS_REGISTRY, STT_REGISTRY):
            nameless = [
                name
                for name, cls in registry.items()
                if name not in getattr(cls, "display_names", {})
            ]
            assert nameless == []

    def test_a_class_with_no_display_name_shows_its_id(self):
        class Bare:
            pass

        assert ProviderLabels({"bare": Bare}).label("bare") == "bare"

    def test_an_endpoint_of_the_users_own_shows_its_label_not_its_id(self):
        labels = ProviderLabels(STT_REGISTRY)
        assert labels.label("custom:omnia-infer (local)") == "omnia-infer (local)"


class TestHint:
    def test_a_cloud_provider_has_no_hint(self):
        assert ProviderLabels(STT_REGISTRY).hint("openai") == ""

    def test_this_computers_own_runtime_says_so(self):
        kinds = {"custom:my-mac": _Kind(omnia_infer=True, this_computer=True)}
        labels = ProviderLabels(STT_REGISTRY, lambda name: kinds.get(name, _Kind()))
        assert labels.hint("custom:my-mac") == "omnia-infer · this computer"

    def test_omnia_infer_elsewhere_names_only_the_product(self):
        kinds = {"custom:gpu-server": _Kind(omnia_infer=True, this_computer=False)}
        labels = ProviderLabels(STT_REGISTRY, lambda name: kinds.get(name, _Kind()))
        assert labels.hint("custom:gpu-server") == "omnia-infer"

    def test_any_other_endpoint_reads_openai_compatible(self):
        labels = ProviderLabels(STT_REGISTRY, lambda _name: _Kind())
        assert labels.hint("custom:my-vllm") == "OpenAI-compatible"

    def test_with_no_endpoint_kinds_given_any_endpoint_still_gets_a_hint(self):
        # The default (no reader injected) never claims an endpoint is this computer's own.
        assert ProviderLabels(STT_REGISTRY).hint("custom:x") == "OpenAI-compatible"


class TestNeedsHint:
    def test_a_collision_with_a_cloud_provider_needs_the_hint_on_the_button_too(self):
        labels = ProviderLabels(STT_REGISTRY)
        # An endpoint labelled exactly like a shipped provider's display name.
        assert labels.needs_hint("custom:OpenAI", ["custom:OpenAI", "openai"]) is True

    def test_no_collision_needs_nothing(self):
        labels = ProviderLabels(STT_REGISTRY)
        assert labels.needs_hint("custom:gpu", ["custom:gpu", "openai"]) is False


class TestOrdered:
    def test_endpoints_this_computers_first_then_cloud_by_display_name(self):
        kinds = {"custom:here": _Kind(this_computer=True)}
        labels = ProviderLabels(TTS_REGISTRY, lambda name: kinds.get(name, _Kind()))
        ordered = labels.ordered(
            ["edge_tts", "custom:elsewhere", "google_translate", "custom:here"]
        )
        assert ordered == [
            "custom:here",
            "custom:elsewhere",
            "edge_tts",
            "google_translate",
        ]

    def test_keys_order_is_kept_within_the_endpoint_group(self):
        labels = ProviderLabels(STT_REGISTRY)
        ordered = labels.ordered(["custom:b", "custom:a"])
        assert ordered == ["custom:b", "custom:a"]


class TestTags:
    def test_tags_carry_label_hint_and_endpoint_flag(self):
        kinds = {"custom:my-mac": _Kind(omnia_infer=True, this_computer=True)}
        labels = ProviderLabels(STT_REGISTRY, lambda name: kinds.get(name, _Kind()))
        tags = labels.tags(["openai", "custom:my-mac"])
        assert tags["openai"] == {"label": "OpenAI", "hint": "", "endpoint": False}
        assert tags["custom:my-mac"] == {
            "label": "my-mac",
            "hint": "omnia-infer · this computer",
            "endpoint": True,
        }
