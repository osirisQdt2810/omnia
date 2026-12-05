"""What the two-source picker offers: Builtin providers with their models, Remote endpoints."""

from __future__ import annotations

from omnia.core import i18n
from omnia.core.providers.stt import LOCAL_STT_MODELS, STT_REGISTRY
from omnia.core.providers.views import ModelSources


class TestModelSources:
    def test_builtin_lists_the_local_engine_with_its_sizes(self):
        (builtin,) = ModelSources(STT_REGISTRY).payload()["builtin"]
        assert builtin["id"] == "faster_whisper"
        assert builtin["label"] == "builtin::faster_whisper"
        assert [m["value"] for m in builtin["models"]] == list(LOCAL_STT_MODELS)

    def test_remote_lists_cloud_providers_then_the_users_endpoints(self):
        remote = ModelSources(STT_REGISTRY, ["custom:infer"]).payload()["remote"]
        assert [entry["id"] for entry in remote] == [
            "openai",
            "openai_compatible",
            "custom:infer",
        ]
        assert remote[-1] == {
            "id": "custom:infer",
            "label": "remote::infer",
            "models": [],
        }

    def test_a_size_not_downloaded_says_what_it_downloads(self):
        sources = ModelSources(
            STT_REGISTRY, size_mb=lambda m: 1528, cached=lambda m: m == "small.en"
        )
        labels = {
            m["value"]: m["label"] for m in sources.payload()["builtin"][0]["models"]
        }
        assert labels["small.en"] == "small.en"
        assert labels["medium.en"] == "medium.en · downloads ~1528 MB"

    def test_without_a_cache_reader_sizes_are_plain(self):
        sources = ModelSources(STT_REGISTRY, size_mb=lambda m: 1528)
        assert sources.model_label("medium.en") == "medium.en"

    def test_the_controls_words_follow_the_interface_language(self):
        try:
            i18n.set_language("vi")
            assert ModelSources.labels()["model_default"] == "(mặc định)"
        finally:
            i18n.set_language("en")
        assert ModelSources.labels()["builtin"].startswith("Builtin")
