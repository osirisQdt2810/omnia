"""Pure tests for the provider-level helpers behind the Settings window.

Usage join, central defaults, the 🔑 Keys cards, the credit notes and the OpenRouter credit
fetch. They describe the PROVIDERS a profile has configured, not any one feature, which is why
they live in ``core`` (``omnia.core.providers.views.accounts``) and are tested headless here.
"""

from __future__ import annotations

from omnia.core.config.models import (
    EdgeTTSSettings,
    LLMSettings,
    OpenAICompatibleLLMSettings,
    OpenAICompatibleSTTSettings,
    PiperTTSSettings,
    STTSettings,
    TTSSettings,
    VietTTSSettings,
)
from omnia.core.providers.llm.openai_compatible import OpenAICompatibleProvider
from omnia.core.providers.views.accounts import (
    KEY_CARD_SPECS,
    canonical_llm_provider,
    central_models,
    credit_note,
    default_models,
    feature_preset_cards,
    key_cards,
    merge_usage,
    stt_options,
)
from tests.conftest import REPO_ROOT, FakeHttpClient


def _llm() -> LLMSettings:
    return LLMSettings(
        provider="openai",
        openai=OpenAICompatibleLLMSettings(
            api_key="k", text_model="gpt-text", image_model="gpt-image"
        ),
    )


class TestMergeUsage:
    def test_left_join_attaches_counts(self):
        models = [{"provider": "openai", "model": "gpt-text"}]
        rows = [
            {
                "kind": "text",
                "provider": "openai",
                "model": "gpt-text",
                "calls": 3,
                "in_chars": 100,
                "out_chars": 50,
                "last_used_ts": 1234.0,
            }
        ]
        merged = merge_usage(models, rows, "text")
        assert merged[0]["calls"] == 3
        assert merged[0]["in_chars"] == 100
        assert merged[0]["out_chars"] == 50
        assert merged[0]["last_used_ts"] == 1234.0

    def test_unrecorded_model_gets_zero_counts(self):
        models = [{"provider": "openai", "model": "gpt-text"}]
        merged = merge_usage(models, [], "text")
        assert merged[0]["calls"] == 0
        assert merged[0]["last_used_ts"] is None

    def test_adhoc_usage_row_not_in_models_is_included(self):
        models = [{"provider": "openai", "model": "gpt-text"}]
        rows = [
            {
                "kind": "text",
                "provider": "gemini",
                "model": "extra",
                "calls": 1,
                "in_chars": 1,
                "out_chars": 1,
                "last_used_ts": 9.0,
            }
        ]
        merged = merge_usage(models, rows, "text")
        keys = {(r["provider"], r["model"]) for r in merged}
        assert ("openai", "gpt-text") in keys
        assert ("gemini", "extra") in keys

    def test_only_joins_matching_kind(self):
        models = [{"provider": "openai", "model": "m"}]
        rows = [
            {
                "kind": "sound",
                "provider": "openai",
                "model": "m",
                "calls": 5,
                "in_chars": 0,
                "out_chars": 0,
                "last_used_ts": None,
            }
        ]
        merged = merge_usage(models, rows, "text")
        # The sound row must not bleed into the text join.
        assert merged == [
            {
                "provider": "openai",
                "model": "m",
                "calls": 0,
                "in_chars": 0,
                "out_chars": 0,
                "in_tokens": 0,
                "out_tokens": 0,
                "last_used_ts": None,
            }
        ]


class TestDefaultModels:
    def test_text_and_image_read_active_llm_models(self):
        defaults = default_models(_llm(), TTSSettings(), STTSettings())
        assert defaults["text"] == {"provider": "openai", "model": "gpt-text"}
        assert defaults["image"] == {"provider": "openai", "model": "gpt-image"}

    def test_sound_reads_active_tts_voice(self):
        tts = TTSSettings(provider="edge_tts", edge_tts=EdgeTTSSettings(voice="v-id"))
        defaults = default_models(_llm(), tts, STTSettings())
        assert defaults["sound"] == {"provider": "edge_tts", "model": "v-id"}

    def test_sound_voiceless_provider_has_blank_model(self):
        # google_translate has no voice field, so the sound default model is blank.
        defaults = default_models(_llm(), TTSSettings(), STTSettings())
        assert defaults["sound"] == {"provider": "google_translate", "model": ""}

    def test_sound_blank_voice_stays_blank_not_model(self):
        # viettts carries an OpenAI-compat model="tts-1" alongside its voice; a blank voice must
        # report blank (the provider's own default), NOT leak the unrelated model id.
        tts = TTSSettings(provider="viettts", viettts=VietTTSSettings(voice=""))
        defaults = default_models(_llm(), tts, STTSettings())
        assert defaults["sound"] == {"provider": "viettts", "model": ""}

    def test_sound_piper_uses_onnx_model_as_voice(self):
        # piper has no voice field — its selectable "voice" is the .onnx model path.
        tts = TTSSettings(provider="piper", piper=PiperTTSSettings(model="vi.onnx"))
        defaults = default_models(_llm(), tts, STTSettings())
        assert defaults["sound"] == {"provider": "piper", "model": "vi.onnx"}

    def test_speech_to_text_reads_the_active_engine_and_its_model(self):
        assert default_models(_llm(), TTSSettings(), STTSettings())["stt"] == {
            "provider": "faster_whisper",
            "model": "small.en",
        }
        cloud = STTSettings(
            provider="openai", openai=OpenAICompatibleSTTSettings(model="whisper-1")
        )
        assert default_models(_llm(), TTSSettings(), cloud)["stt"] == {
            "provider": "openai",
            "model": "whisper-1",
        }


class TestSpeechToTextOptions:
    def test_every_registered_engine_and_the_local_sizes(self):
        from omnia.core.providers.stt import LOCAL_STT_MODELS, available_stt_providers

        options = stt_options()

        assert options["providers"] == list(available_stt_providers())
        assert options["local"] in options["providers"]
        assert options["local_models"] == list(LOCAL_STT_MODELS)


class _PresetRepo:
    """Only what the Per feature cards read off a repository."""

    def __init__(self, presets: dict | None = None, off: tuple = ()) -> None:
        self.presets = presets or {}
        self.off = off

    def ai_preset(self, plugin_id):
        from omnia.core.ai_presets import AIPreset

        return AIPreset(self.presets.get(plugin_id, {}))

    def is_enabled(self, plugin_id):
        return plugin_id not in self.off


class TestFeaturePresetCards:
    @staticmethod
    def _cards(repo=None):
        import omnia.plugins  # noqa: F401  (registration side effect)

        return {
            card["id"]: card for card in feature_preset_cards(repo or _PresetRepo())
        }

    def test_one_card_per_feature_that_does_ai_work_and_per_omnia_consumer(self):
        assert set(self._cards()) == {
            "assistant",
            "smart_notes",
            "phrase_check",
            "voice_answer",
        }

    def test_omnias_consumers_lead_then_features_in_the_settings_list_order(self):
        import omnia.plugins  # noqa: F401
        from omnia.core.ai_presets import OMNIA_AI_CONSUMERS
        from omnia.core.registry import FEATURE_REGISTRY

        ids = [card["id"] for card in feature_preset_cards(_PresetRepo())]
        consumers = [consumer.id for consumer in OMNIA_AI_CONSUMERS]
        features = ids[len(consumers) :]

        assert ids[: len(consumers)] == consumers
        assert features == sorted(
            features,
            key=lambda pid: (FEATURE_REGISTRY[pid].order, FEATURE_REGISTRY[pid].name),
        )

    def test_the_assistant_card_is_always_on_with_its_stored_choice(self):
        from omnia.core.ai_presets import AIChoice

        repo = _PresetRepo(
            {"assistant": {"text": AIChoice("custom:home", "qwen")}},
            off=("assistant",),  # a consumer has no switch; the enable map is not read
        )

        card = self._cards(repo)["assistant"]

        assert card["name"] == "Omnia Assistant"
        assert card["enabled"] is True
        assert card["usage"] == ""
        assert card["guide"] == "assistant"
        assert card["needs"] == [
            {
                "kind": "text",
                "purpose": "Answers your questions about Omnia, Anki and your own "
                "decks, from Omnia's guides and your collection.",
                "provider": "custom:home",
                "model": "qwen",
            },
            {
                "kind": "stt",
                "purpose": "Turns a question you say into text in the Assistant's box.",
                "provider": "",
                "model": "",
            },
        ]

    def test_the_assistant_card_follows_omnias_language(self):
        from omnia.core import i18n

        i18n.set_language("vi")

        card = self._cards()["assistant"]

        assert card["name"] == "Trợ lý Omnia"
        assert card["needs"][0]["purpose"].startswith("Trả lời câu hỏi")

    def test_each_need_carries_its_purpose_and_current_choice(self):
        from omnia.core.ai_presets import AIChoice

        repo = _PresetRepo(
            {"voice_answer": {"stt": AIChoice("faster_whisper", "tiny.en")}}
        )

        needs = self._cards(repo)["voice_answer"]["needs"]

        assert [need["kind"] for need in needs] == ["stt", "text"]
        assert needs[0]["provider"] == "faster_whisper"
        assert needs[0]["model"] == "tiny.en"
        assert needs[1]["provider"] == needs[1]["model"] == ""
        assert needs[0]["purpose"] == "Turns your spoken answer into text."

    def test_a_feature_that_is_off_says_so(self):
        cards = self._cards(_PresetRepo(off=("phrase_check",)))

        assert cards["phrase_check"]["enabled"] is False
        assert cards["smart_notes"]["enabled"] is True

    def test_the_words_follow_omnias_language(self):
        from omnia.core import i18n

        i18n.set_language("vi")

        card = self._cards()["phrase_check"]

        assert card["needs"][0]["purpose"] == "Sửa cụm từ và giải thích từng chỗ sửa."


class TestKeyCards:
    def test_lists_managed_providers_in_order(self):
        cards = key_cards(_llm())
        assert [c["id"] for c in cards] == [
            "gemini",
            "gemini_vertex",
            "openrouter",
        ]

    def test_there_is_no_card_for_the_retired_slot(self):
        """Not even for a slot with an address in it: a server of your own is a named
        endpoint now, and one card per way of doing a thing is the point (ADR-022)."""
        llm = _llm()
        llm.openai_compatible.base_url = "http://127.0.0.1:1/v1"

        assert "openai_compatible" not in {c["id"] for c in key_cards(llm)}

    def test_a_moved_slot_is_the_active_self_hosted_card(self, config_dir):
        from omnia.core.config.repository import ConfigRepository
        from omnia.core.config.storage.loader import ConfigLoader

        (config_dir / "providers.toml").write_text(
            '[llm]\nprovider = "openai_compatible"\n\n'
            '[llm.openai_compatible]\nbase_url = "http://127.0.0.1:1/v1"\n'
            'api_key = "tok"\n',
            encoding="utf-8",
        )
        repo = ConfigRepository(ConfigLoader(config_dir))
        repo.migrate_legacy_endpoint()

        by_id = {c["id"]: c for c in key_cards(repo.llm_settings())}
        card = by_id["custom:Self-hosted"]
        values = {f["key"]: f["value"] for f in card["fields"]}

        assert card["active"] is True
        assert values["base_url"] == "http://127.0.0.1:1/v1"

    def test_only_openrouter_has_live_credit(self):
        by_id = {c["id"]: c for c in key_cards(_llm())}
        assert by_id["openrouter"]["credit"] == "live"
        assert by_id["gemini"]["credit"] == "note"
        assert by_id["gemini_vertex"]["credit"] == "note"

    def test_active_provider_is_flagged(self):
        llm = LLMSettings(
            provider="openrouter",
            openrouter=OpenAICompatibleLLMSettings(api_key="or-k"),
        )
        by_id = {c["id"]: c for c in key_cards(llm)}
        assert by_id["openrouter"]["active"] is True
        assert by_id["gemini"]["active"] is False

    def test_field_values_reflect_config(self):
        llm = LLMSettings(provider="gemini")
        llm.gemini.api_key = "secret-key"
        by_id = {c["id"]: c for c in key_cards(llm)}
        api_field = by_id["gemini"]["fields"][0]
        assert api_field == {
            "key": "api_key",
            "label": "API key",
            "type": "secret",
            "value": "secret-key",
            "placeholder": "",
        }

    def test_vertex_exposes_a_browseable_json_file_field(self):
        by_id = {c["id"]: c for c in key_cards(_llm())}
        file_fields = [
            f for f in by_id["gemini_vertex"]["fields"] if f["type"] == "file"
        ]
        assert len(file_fields) == 1
        assert file_fields[0]["key"] == "credentials_path"

    def test_every_link_into_this_repository_resolves(self):
        """A self-hosted card's "How to connect one" opens a file of THIS repository on GitHub.

        Moving that file breaks the link with nothing to say so, which is what moving the
        guides into ``docs/`` would have done; so each link is checked against the tree.
        """
        llm = _llm()
        llm.custom["gpu"] = OpenAICompatibleLLMSettings(
            base_url="http://127.0.0.1:1/v1"
        )
        prefix = "https://github.com/osirisQdt2810/omnia/blob/main/"
        links = [c["console"][1] for c in key_cards(llm)]
        ours = [link for link in links if link.startswith(prefix)]

        assert len(ours) >= 1, "the self-hosted cards lost their guide link"
        for link in ours:
            target = REPO_ROOT / link[len(prefix) :].split("#")[0]
            assert target.is_file(), f"{link} points at nothing in this repository"


class TestFetchCredit:
    def _provider(self, base_url: str, http) -> OpenAICompatibleProvider:
        return OpenAICompatibleProvider(api_key="k", base_url=base_url, http=http)

    def test_openrouter_parses_remaining(self):
        http = FakeHttpClient(
            json={"data": {"total_credits": 10.0, "total_usage": 3.5}}
        )
        provider = self._provider("https://openrouter.ai/api/v1", http)
        credit = provider.fetch_credit()
        assert credit == {"total": 10.0, "used": 3.5, "remaining": 6.5}
        # It GETs the /credits endpoint with the api key.
        method, url, _params, headers = http.calls[0]
        assert method == "get_json"
        assert url.endswith("/credits")
        assert headers["Authorization"] == "Bearer k"

    def test_non_openrouter_returns_none(self):
        http = FakeHttpClient(json={"data": {"total_credits": 1, "total_usage": 0}})
        provider = self._provider("https://api.openai.com/v1", http)
        assert provider.fetch_credit() is None
        assert http.calls == []  # never hit the network for a non-OpenRouter endpoint

    def test_error_returns_none(self):
        def boom(*_a, **_k):
            raise KeyError("missing data")

        http = FakeHttpClient(responder=boom)
        provider = self._provider("https://openrouter.ai/api/v1", http)
        assert provider.fetch_credit() is None


class TestUsageForACustomEndpointJoins:
    """A user's own endpoint is an openai-compatible one under a name they chose.

    The usage recorder writes each row under the provider CLASS name, so every openai-family
    id collapses to `openai_compatible`. The registry does not know a `custom:` name, so it
    passed through unchanged and the join key never matched: the usage table showed a
    `custom:gpu` row with zero calls beside an `openai_compatible` row carrying the counts
    those very calls had made.
    """

    def _canonical(self, provider):
        return canonical_llm_provider(provider)

    def test_a_custom_endpoint_resolves_to_the_class_that_serves_it(self):
        assert self._canonical("custom:gpu") == self._canonical("openai_compatible")

    def test_the_shipped_family_still_collapses(self):
        assert self._canonical("openrouter") == self._canonical("openai_compatible")

    def test_a_provider_of_its_own_is_left_alone(self):
        assert self._canonical("gemini") != self._canonical("openai_compatible")

    def test_a_name_nothing_knows_passes_through(self):
        assert self._canonical("not-a-provider") == "not-a-provider"


class TestASelfHostedModelIdCanBeEntered:
    """There has to be somewhere to TYPE the model id, or the design is circular.

    A self-hosted endpoint has no curated ids, so the per-field and default-model pickers offer
    only what is already configured — and if they were the only way to configure it, a fresh
    install could never set one. The Keys card is where it is typed.
    """

    def _card(self):
        from omnia.core.config.models import LLMSettings

        llm = LLMSettings.parse_obj({"custom": {"mine": {}}})
        return next(c for c in key_cards(llm) if c["id"] == "custom:mine")

    def test_the_text_model_is_a_typed_field(self):
        fields = {f["key"]: f for f in self._card()["fields"]}

        assert (
            "text_model" in fields
        ), "the model id can be picked from a list that only contains itself"
        # "model": still a free-text box (typed), which the page can also fill from the
        # endpoint's own list — see tests/gui/ai_settings/test_endpoint_models.py.
        assert fields["text_model"]["type"] == "model"

    def test_the_image_model_is_a_typed_field(self):
        fields = {f["key"]: f for f in self._card()["fields"]}

        assert "image_model" in fields
        assert fields["image_model"]["type"] == "model"

    def test_the_address_and_the_key_are_there_too(self):
        keys = {f["key"] for f in self._card()["fields"]}

        assert {"base_url", "api_key"} <= keys

    def test_a_vendor_card_does_not_grow_model_fields(self):
        """Their ids ARE curated, so a free-text box next to a good list is a way to typo one."""
        from omnia.core.config.models import LLMSettings

        gemini = next(c for c in key_cards(LLMSettings()) if c["id"] == "gemini")

        assert "text_model" not in {f["key"] for f in gemini["fields"]}


class TestCentralModels:
    """The rows every profile lists, before any feature adds its own."""

    def test_one_row_per_kind_from_the_central_defaults(self):
        models = central_models(_llm(), TTSSettings())

        assert models == {
            "text": [{"provider": "openai_compatible", "model": "gpt-text"}],
            "image": [{"provider": "openai_compatible", "model": "gpt-image"}],
            "sound": [{"provider": "google_translate", "model": "(default)"}],
        }

    def test_an_unset_model_reads_default(self):
        # A new endpoint claims no image model (ADR-022), so there is no id to name.
        llm = LLMSettings.parse_obj({"provider": "custom:gpu", "custom": {"gpu": {}}})

        assert central_models(llm, TTSSettings())["image"][0]["model"] == "(default)"

    def test_a_custom_endpoint_is_named_as_the_recorder_names_it(self):
        llm = LLMSettings.parse_obj({"provider": "custom:gpu", "custom": {"gpu": {}}})

        rows = central_models(llm, TTSSettings())["text"]

        assert rows[0]["provider"] == "openai_compatible"


class TestCreditNote:
    def test_a_known_provider_gets_its_own_sentence(self):
        assert "Vertex" in credit_note("gemini_vertex")

    def test_an_unknown_provider_gets_the_generic_one(self):
        assert credit_note("nobody") == (
            "This provider exposes no credit/quota API — check its console."
        )


class TestKeyCardSpecsArePublic:
    def test_every_shipped_card_is_built_from_the_public_specs(self):
        """The recipe for a new LLM provider names this list; it must be the one in use."""
        ids = [c["id"] for c in key_cards(LLMSettings())]

        assert ids == [spec["id"] for spec in KEY_CARD_SPECS]
