"""``builtin::<name>`` / ``remote::<name>``: the one way a picker names a provider (pure)."""

from __future__ import annotations

import pytest

from omnia.core.providers.base import BUILTIN, REMOTE
from omnia.core.providers.llm.registry import LLM_REGISTRY
from omnia.core.providers.stt import STT_REGISTRY
from omnia.core.providers.tts import TTS_REGISTRY
from omnia.core.providers.views import ProviderLabels


class TestProviderLabels:
    @pytest.mark.parametrize(
        ("registry", "name", "label"),
        [
            (STT_REGISTRY, "faster_whisper", "builtin::faster-whisper"),
            (STT_REGISTRY, "openai", "remote::OpenAI"),
            (STT_REGISTRY, "openai_compatible", "remote::OpenAI-compatible"),
            (TTS_REGISTRY, "piper", "builtin::Piper"),
            (TTS_REGISTRY, "kokoro", "builtin::Kokoro"),
            (TTS_REGISTRY, "viettts", "builtin::VietTTS"),
            (TTS_REGISTRY, "edge_tts", "remote::Edge TTS"),
            (TTS_REGISTRY, "google_translate", "remote::Google Translate"),
            (TTS_REGISTRY, "google_cloud", "remote::Google Cloud TTS"),
            (LLM_REGISTRY, "gemini", "remote::Gemini (AI Studio)"),
            (LLM_REGISTRY, "gemini_vertex", "remote::Gemini (Vertex)"),
            (LLM_REGISTRY, "openrouter", "remote::OpenRouter"),
        ],
    )
    def test_each_provider_is_tagged_and_named_by_its_display_name(
        self, registry, name, label
    ):
        assert ProviderLabels(registry).label(name) == label

    @pytest.mark.parametrize(
        "registry",
        [LLM_REGISTRY, TTS_REGISTRY, STT_REGISTRY],
        ids=["llm", "tts", "stt"],
    )
    def test_every_shipped_provider_has_a_display_name(self, registry):
        """A name with none falls back to its id (``remote::gemini_vertex``), which is what
        every picker showed before; a new provider must say how it is called."""
        nameless = [
            name
            for name, cls in registry.items()
            if name not in getattr(cls, "display_names", {})
        ]
        assert nameless == []

    def test_a_class_with_no_display_name_shows_its_id(self):
        class Bare:
            pass

        assert ProviderLabels({"bare": Bare}).label("bare") == "remote::bare"

    def test_an_endpoint_of_the_users_own_is_remote_and_shows_its_label(self):
        labels = ProviderLabels(STT_REGISTRY)
        assert labels.locality("custom:omnia-infer (local)") == REMOTE
        assert (
            labels.label("custom:omnia-infer (local)") == "remote::omnia-infer (local)"
        )

    def test_a_name_this_build_does_not_know_is_remote(self):
        assert ProviderLabels(STT_REGISTRY).locality("from-a-newer-build") == REMOTE

    def test_builtin_comes_before_remote_order_kept_within(self):
        labels = ProviderLabels(TTS_REGISTRY)
        assert labels.ordered(["edge_tts", "piper", "custom:x", "kokoro"]) == [
            "piper",
            "kokoro",
            "edge_tts",
            "custom:x",
        ]

    def test_only_the_runtimes_omnia_manages_are_builtin(self):
        builtin = {
            (kind, name)
            for kind, registry in (("stt", STT_REGISTRY), ("tts", TTS_REGISTRY))
            for name in registry
            if ProviderLabels(registry).locality(name) == BUILTIN
        }
        assert builtin == {
            ("stt", "faster_whisper"),
            ("tts", "piper"),
            ("tts", "kokoro"),
            ("tts", "viettts"),
        }
