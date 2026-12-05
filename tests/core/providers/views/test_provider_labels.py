"""``builtin::<name>`` / ``remote::<name>``: the one way a picker names a provider (pure)."""

from __future__ import annotations

import pytest

from omnia.core.providers.base import BUILTIN, REMOTE
from omnia.core.providers.stt import STT_REGISTRY
from omnia.core.providers.tts import TTS_REGISTRY
from omnia.core.providers.views import ProviderLabels


class TestProviderLabels:
    @pytest.mark.parametrize(
        ("registry", "name", "label"),
        [
            (STT_REGISTRY, "faster_whisper", "builtin::faster_whisper"),
            (STT_REGISTRY, "openai", "remote::openai"),
            (TTS_REGISTRY, "piper", "builtin::piper"),
            (TTS_REGISTRY, "kokoro", "builtin::kokoro"),
            (TTS_REGISTRY, "viettts", "builtin::viettts"),
            (TTS_REGISTRY, "edge_tts", "remote::edge_tts"),
            (TTS_REGISTRY, "google_translate", "remote::google_translate"),
        ],
    )
    def test_each_provider_is_tagged_by_where_its_model_runs(
        self, registry, name, label
    ):
        assert ProviderLabels(registry).label(name) == label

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
