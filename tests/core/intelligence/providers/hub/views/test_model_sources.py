"""What a model picker offers: one ordered list of providers, each with its models (ADR-073)."""

from __future__ import annotations

from dataclasses import dataclass

from omnia.core.intelligence.providers.hub.views import ModelSources
from omnia.core.intelligence.providers.presets import AUTO_VOICES
from omnia.core.intelligence.providers.stt import CLOUD_STT_MODELS, STT_REGISTRY
from omnia.core.language import i18n


@dataclass(frozen=True)
class _Kind:
    omnia_infer: bool = False
    this_computer: bool = False


def _endpoint_kinds(kinds: dict) -> object:
    return lambda name: kinds.get(name, _Kind())


class TestModelSources:
    def test_cloud_providers_are_listed_with_no_hint(self):
        providers = ModelSources(STT_REGISTRY).payload()["providers"]
        by_id = {p["id"]: p for p in providers}
        assert set(by_id) == {"openai", "openai_compatible", "groq"}
        assert by_id["openai"]["hint"] == ""
        assert by_id["openai"]["modes"] is False
        assert by_id["openai"]["models"] == []  # no curated list given

    def test_endpoints_are_listed_live_before_cloud_providers(self):
        providers = ModelSources(STT_REGISTRY, ["custom:infer"]).payload()["providers"]
        assert [p["id"] for p in providers] == [
            "custom:infer",
            "groq",
            "openai",
            "openai_compatible",
        ]
        assert providers[0] == {
            "id": "custom:infer",
            "label": "infer",
            # Any endpoint not recognised as omnia-infer reads as a plain OpenAI-compatible
            # one (§5.4's "Any other endpoint" row).
            "hint": "OpenAI-compatible",
            "modes": False,
            "live": True,
            "models": [],
        }

    def test_an_omnia_infer_endpoint_carries_the_modes_flag_and_hint(self):
        kinds = _endpoint_kinds(
            {"custom:gpu": _Kind(omnia_infer=True, this_computer=True)}
        )
        providers = ModelSources(
            STT_REGISTRY, ["custom:gpu"], endpoint_kinds=kinds
        ).payload()["providers"]
        entry = next(p for p in providers if p["id"] == "custom:gpu")
        assert entry["modes"] is True
        assert entry["hint"] == "omnia-infer · this computer"

    def test_openai_lists_its_models_and_a_server_of_your_own_keeps_none(self):
        providers = ModelSources(
            STT_REGISTRY, remote_models=lambda name: CLOUD_STT_MODELS.get(name, ())
        ).payload()["providers"]
        offered = {p["id"]: [m["value"] for m in p["models"]] for p in providers}

        assert offered["openai"] == [
            "whisper-1",
            "gpt-4o-mini-transcribe",
            "gpt-4o-transcribe",
        ]
        # openai_compatible is a server whose models are its operator's: never swapped
        # for OpenAI's catalogue (its configured model stays, shown as saved).
        assert offered["openai_compatible"] == []

    def test_it_says_its_kind_for_the_endpoint_lists(self):
        assert ModelSources(STT_REGISTRY, kind="stt").payload()["kind"] == "stt"

    def test_a_shipped_remote_providers_curated_models_can_be_given(self):
        providers = ModelSources(
            STT_REGISTRY, remote_models=lambda name: ["m-" + name]
        ).payload()["providers"]
        openai = next(p for p in providers if p["id"] == "openai")
        assert openai["models"] == [{"value": "m-openai", "label": "m-openai"}]

    def test_the_controls_words_follow_the_interface_language(self):
        try:
            i18n.set_language("vi")
            assert ModelSources.labels()["model_default"] == "(mặc định)"
        finally:
            i18n.set_language("en")
        assert ModelSources.labels()["provider"] == "Provider"


class TestSoundHasThreeLevels:
    """Provider → Model → Voice for every provider: a cloud one's models and voices are known
    here; an endpoint's are asked of it."""

    @staticmethod
    def _providers(**kwargs) -> dict:
        from omnia.core.intelligence.providers.tts.registry import TTS_REGISTRY

        sources = ModelSources(TTS_REGISTRY, kind="tts", **kwargs)
        return {p["id"]: p for p in sources.payload()["providers"]}

    def test_a_cloud_provider_lists_its_one_model_and_its_voices(self):
        openai = self._providers()["openai"]

        assert [m["value"] for m in openai["models"]] == ["gpt-4o-mini-tts"]
        voices = {v["value"]: v for v in openai["voices"]}
        assert voices["nova"] == {
            "value": "nova",
            "label": "English · Nova · Female",
            "model": "gpt-4o-mini-tts",
        }

    def test_a_provider_whose_voices_name_no_model_has_its_own_unnamed_one(self):
        edge = self._providers()["edge_tts"]

        assert edge["models"] == [{"value": "", "label": "(default)"}]
        assert edge["voices"] and {v["model"] for v in edge["voices"]} == {""}

    def test_an_endpoints_voices_are_asked_of_it_never_listed_here(self):
        (entry,) = ModelSources(
            {}, ["custom:box"], kind="tts", endpoint_models=lambda _e: ["kokoro-82m"]
        ).payload()["providers"]

        assert entry["live"] is True and "voices" not in entry
        assert entry["models"] == [{"value": "kokoro-82m", "label": "kokoro-82m"}]

    def test_omnias_default_names_its_voice_too(self):
        from omnia.core.intelligence.providers.tts.registry import TTS_REGISTRY

        payload = ModelSources(
            TTS_REGISTRY,
            kind="tts",
            inherited=("openai", "gpt-4o-mini-tts", "", "nova"),
        ).payload()

        assert payload["inherit"]["label"] == (
            "Omnia’s default — OpenAI · gpt-4o-mini-tts · nova"
        )


class TestAutoDetectIsAVoice:
    """Auto-detect is one of every model's voices, never a provider of its own."""

    @staticmethod
    def _payload(**kwargs) -> dict:
        from omnia.core.intelligence.providers.tts.registry import TTS_REGISTRY

        return ModelSources(TTS_REGISTRY, kind="tts", **kwargs).payload()

    def test_no_provider_is_auto_detect(self):
        payload = self._payload(auto_voices=("en", "vi"))

        assert AUTO_VOICES not in [p["id"] for p in payload["providers"]]

    def test_it_is_offered_as_a_voice_with_its_languages(self):
        assert self._payload(auto_voices=("ar", "en", "vi"))["auto_voice"] == {
            "value": AUTO_VOICES,
            "label": "Auto-detect (ar, en, vi)",
            "offered": True,
        }

    def test_with_no_language_mapped_it_is_named_but_not_offered(self):
        assert self._payload()["auto_voice"] == {
            "value": AUTO_VOICES,
            "label": "Auto-detect (per language)",
            "offered": False,
        }

    def test_only_sound_has_it(self):
        assert "auto_voice" not in ModelSources(STT_REGISTRY, kind="stt").payload()

    def test_omnias_default_on_auto_detect_says_so(self):
        payload = self._payload(
            auto_voices=("en",), inherited=("edge_tts", "", "", AUTO_VOICES)
        )

        assert payload["inherit"]["label"] == (
            "Omnia’s default — Edge TTS · Auto-detect (en)"
        )

    def test_its_words_are_a_pair(self):
        try:
            i18n.set_language("vi")
            label = ModelSources.auto_voice_label(("en", "vi"))
            words = ModelSources.labels()
        finally:
            i18n.set_language("en")
        assert label == "Tự nhận diện (en, vi)"
        assert words["voice_auto"] == "Tự nhận diện (theo ngôn ngữ)"
        assert ModelSources.labels()["voice_auto_langs"] == "Auto-detect ({langs})"


class TestOrdering:
    def test_this_computers_endpoint_comes_before_another_endpoint(self):
        kinds = _endpoint_kinds({"custom:here": _Kind(this_computer=True)})
        providers = ModelSources(
            STT_REGISTRY, ["custom:elsewhere", "custom:here"], endpoint_kinds=kinds
        ).payload()["providers"]
        ids = [p["id"] for p in providers if p["id"].startswith("custom:")]
        assert ids == ["custom:here", "custom:elsewhere"]

    def test_cloud_providers_are_ordered_by_display_name(self):
        from omnia.core.intelligence.providers.tts.registry import TTS_REGISTRY

        providers = ModelSources(TTS_REGISTRY).payload()["providers"]
        shipped = [p["label"] for p in providers if not p.get("live")]
        assert shipped == sorted(shipped)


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

        providers = ModelSources(
            STT_REGISTRY,
            llm.custom_providers(),
            endpoint_models=lambda endpoint: llm.endpoint_models(endpoint, "stt"),
        ).payload()["providers"]

        served = {p["id"]: p["models"] for p in providers}
        assert served["custom:omnia-infer (local)"] == [
            {"value": "whisper-small.en", "label": "whisper-small.en"}
        ]
        assert served["custom:plain"] == []  # typed, as before

    def test_a_speech_picker_never_offers_a_model_that_hears_sounds_only(self):
        def served(_endpoint):
            return ["wav2vec2-phonemes-large", "whisper-small.en"]

        speech = ModelSources({}, ["custom:box"], kind="stt", endpoint_models=served)
        sounds = ModelSources(
            {}, ["custom:box"], kind="phonemes", endpoint_models=served
        )

        assert [m["value"] for m in speech.payload()["providers"][0]["models"]] == [
            "whisper-small.en"
        ]
        assert len(sounds.payload()["providers"][0]["models"]) == 2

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

    def test_it_says_the_provider_and_the_model(self):
        sources = ModelSources(STT_REGISTRY, inherited=("openai", "whisper-1"))

        assert sources.payload()["inherit"] == {
            "label": "Omnia’s default — OpenAI · whisper-1"
        }

    def test_an_endpoint_is_said_by_its_label(self):
        sources = ModelSources(
            STT_REGISTRY, ["custom:gpu"], inherited=("custom:gpu", "")
        )

        assert sources.inherit_label("custom:gpu", "") == "Omnia’s default — gpu"

    def test_it_follows_the_interface_language(self):
        try:
            i18n.set_language("vi")
            label = ModelSources(STT_REGISTRY).inherit_label("openai", "")
            words = ModelSources.labels()
        finally:
            i18n.set_language("en")
        assert label == "Mặc định của Omnia — OpenAI"
        assert words["loading"] == "Đang tải danh sách model…"
