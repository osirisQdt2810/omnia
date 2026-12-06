"""What the two-source picker offers: Builtin providers with their models, Remote endpoints."""

from __future__ import annotations

from omnia.core import i18n
from omnia.core.providers.stt import LOCAL_STT_MODELS, STT_REGISTRY
from omnia.core.providers.views import ModelSources


class TestModelSources:
    def test_builtin_lists_the_local_engine_with_its_sizes(self):
        (builtin,) = ModelSources(STT_REGISTRY).payload()["builtin"]
        assert builtin["id"] == "faster_whisper"
        assert builtin["label"] == "builtin::faster-whisper"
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
            "live": True,  # the control asks the endpoint itself for its models
            "models": [],
        }
        # Without curated lists, no remote engine claims models of its own.
        assert remote[0]["models"] == [] and remote[1]["models"] == []

    def test_openai_lists_its_models_and_a_server_of_your_own_keeps_none(self):
        from omnia.core.providers.stt import CLOUD_STT_MODELS

        remote = ModelSources(
            STT_REGISTRY, remote_models=lambda name: CLOUD_STT_MODELS.get(name, ())
        ).payload()["remote"]
        offered = {
            entry["id"]: [m["value"] for m in entry["models"]] for entry in remote
        }

        assert offered["openai"] == [
            "whisper-1",
            "gpt-4o-mini-transcribe",
            "gpt-4o-transcribe",
        ]
        # openai_compatible is a server whose models are its operator's: never swapped
        # for OpenAI's catalogue (its configured model stays, shown as saved).
        assert offered["openai_compatible"] == []

    def test_the_speech_options_offer_openais_models_under_openai_only(self):
        from omnia.core.providers.views.accounts import stt_options

        assert set(stt_options()["offered"]) == {"openai"}

    def test_it_says_its_kind_for_the_endpoint_lists(self):
        assert ModelSources(STT_REGISTRY, kind="stt").payload()["kind"] == "stt"

    def test_a_shipped_remote_providers_curated_models_can_be_given(self):
        remote = ModelSources(
            STT_REGISTRY, remote_models=lambda name: ["m-" + name]
        ).payload()["remote"]

        assert remote[0]["models"] == [{"value": "m-openai", "label": "m-openai"}]

    def test_a_size_not_downloaded_says_what_it_downloads(self):
        sources = ModelSources(
            STT_REGISTRY, size_mb=lambda m: 1528, cached=lambda m: m == "small.en"
        )
        labels = {
            m["value"]: m["label"] for m in sources.payload()["builtin"][0]["models"]
        }
        # The builtin engine says where it runs each size.
        assert labels["small.en"] == "small.en · CPU"
        assert labels["medium.en"] == "medium.en · CPU · downloads ~1528 MB"

    def test_a_builtin_model_carries_its_facts_apart_for_the_menu(self):
        sources = ModelSources(
            STT_REGISTRY, size_mb=lambda m: 1528, cached=lambda m: m == "small.en"
        )
        models = {m["value"]: m for m in sources.payload()["builtin"][0]["models"]}

        assert models["medium.en"] == {
            "value": "medium.en",
            "label": "medium.en · CPU · downloads ~1528 MB",
            "name": "medium.en",
            "runs_on": "CPU",
            "note": "downloads ~1528 MB",
        }
        assert models["small.en"]["note"] == ""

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


class TestWhatAnEndpointServes:
    def test_an_endpoint_serving_a_speech_model_lists_it(self, config_repo):
        config_repo.add_custom_provider("llm", "omnia-infer (local)")
        config_repo.add_custom_provider("llm", "plain")
        config_repo.set_provider_fields(
            "llm",
            "custom:omnia-infer (local)",
            [("stt_model", "text", "whisper-small.en")],
        )
        llm = config_repo.llm_settings()

        remote = ModelSources(
            STT_REGISTRY,
            llm.custom_providers(),
            endpoint_models=lambda endpoint: llm.endpoint_models(endpoint, "stt"),
        ).payload()["remote"]

        served = {entry["id"]: entry["models"] for entry in remote}
        assert served["custom:omnia-infer (local)"] == [
            {"value": "whisper-small.en", "label": "whisper-small.en"}
        ]
        assert served["custom:plain"] == []  # typed, as before

    def test_each_kind_reads_its_own_field(self, config_repo):
        config_repo.add_custom_provider("llm", "e")
        config_repo.set_provider_fields(
            "llm",
            "custom:e",
            [("text_model", "text", "q"), ("stt_model", "text", "w")],
        )
        llm = config_repo.llm_settings()

        assert llm.endpoint_models("custom:e", "text") == ["q"]
        assert llm.endpoint_models("custom:e", "stt") == ["w"]
        assert llm.endpoint_models("custom:e", "image") == []
        assert llm.endpoint_models("gemini", "text") == []


class TestOmniasDefault:
    def test_it_is_not_offered_unless_given(self):
        assert "inherit" not in ModelSources(STT_REGISTRY).payload()

    def test_it_says_the_provider_by_its_tag_and_the_model(self):
        sources = ModelSources(STT_REGISTRY, inherited=("faster_whisper", "small.en"))

        assert sources.payload()["inherit"] == {
            "label": "Omnia’s default — builtin::faster-whisper · small.en"
        }

    def test_a_provider_with_its_own_model_is_said_alone(self):
        sources = ModelSources(STT_REGISTRY, inherited=("custom:gpu", ""))

        assert sources.inherit_label("custom:gpu", "") == (
            "Omnia’s default — remote::gpu"
        )

    def test_it_follows_the_interface_language(self):
        try:
            i18n.set_language("vi")
            label = ModelSources(STT_REGISTRY).inherit_label("faster_whisper", "")
            words = ModelSources.labels()
        finally:
            i18n.set_language("en")
        assert label == "Mặc định của Omnia — builtin::faster-whisper"
        assert words["kept"] == "{model} (đã lưu)"
