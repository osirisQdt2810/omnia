"""Pure tests for the provider-level helpers behind the Settings window.

Usage join, central defaults, the 🔑 Keys cards, the credit notes and the OpenRouter credit
fetch. They describe the PROVIDERS a profile has configured, not any one feature, which is why
they live in ``core`` (``omnia.core.intelligence.providers.hub.views.accounts``) and are tested headless here.
"""

from __future__ import annotations

import pytest

from omnia.core.components.config.models import (
    EdgeTTSSettings,
    LLMSettings,
    OpenAICompatibleLLMSettings,
    OpenAICompatibleSTTSettings,
    STTSettings,
    TTSSettings,
)
from omnia.core.intelligence.providers.hub.views.accounts import (
    KEY_CARD_SPECS,
    card_state,
    central_models,
    credit_note,
    default_models,
    key_cards,
    merge_usage,
    stt_options,
)
from omnia.core.intelligence.providers.llm.openai_compatible import (
    OpenAICompatibleProvider,
)
from omnia.core.intelligence.providers.presets import AUTO_VOICES
from omnia.core.system.native_runtimes import wakers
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
                "label": "OpenAI",
                "model": "m",
                "voice": "",
                "calls": 0,
                "in_chars": 0,
                "out_chars": 0,
                "in_tokens": 0,
                "out_tokens": 0,
                "last_used_ts": None,
            }
        ]

    def test_the_most_called_come_first_and_the_unused_last(self):
        models = [{"provider": "gemini", "model": m} for m in ("unused", "few")]
        rows = [
            {"kind": "text", "provider": "gemini", "model": m, "calls": n}
            for m, n in (("few", 2), ("many", 1204))
        ]

        merged = merge_usage(models, rows, "text")

        assert [r["model"] for r in merged] == ["many", "few", "unused"]

    def test_two_endpoints_are_two_rows(self):
        rows = [
            {"kind": "text", "provider": p, "model": "m", "calls": n}
            for p, n in (("custom:home-server", 3), ("custom:other", 1))
        ]

        merged = merge_usage([], rows, "text")

        assert [(r["label"], r["calls"]) for r in merged] == [
            ("home-server", 3),
            ("other", 1),
        ]


def _in_use(provider: str, model: str = "", voice: str = "") -> dict:
    return {"provider": provider, "model": model, "voice": voice}


def _old(kind: str, provider: str, model: str, calls: int = 5, ts: float = 9.0) -> dict:
    """A row as every build before the ``voice`` key stored it."""
    return {
        "kind": kind,
        "provider": provider,
        "model": model,
        "calls": calls,
        "in_chars": 10,
        "out_chars": 20,
        "in_tokens": 0,
        "out_tokens": 0,
        "last_used_ts": ts,
    }


def _shown(merged: list[dict]) -> list[tuple]:
    return [(r["label"], r["model"], r["voice"], r["calls"]) for r in merged]


class TestRowsAnOlderBuildStored:
    """They are synced and never rewritten (ADR-010), so each reading sorts them out."""

    def test_an_old_sound_row_s_model_is_its_voice(self):
        rows = [_old("sound", "edge_tts", "en-US-AriaNeural")]

        assert _shown(merge_usage([], rows, "sound")) == [
            ("Edge TTS", "", "en-US-AriaNeural", 5)
        ]

    def test_it_is_counted_with_what_the_same_voice_speaks_now(self):
        rows = [
            _old("sound", "edge_tts", "en-US-AriaNeural", 5, ts=9.0),
            {**_old("sound", "edge_tts", "", 2, ts=4.0), "voice": "en-US-AriaNeural"},
        ]

        (row,) = merge_usage([], rows, "sound")

        assert (row["calls"], row["in_chars"], row["last_used_ts"]) == (7, 20, 9.0)

    def test_an_old_default_voice_is_the_default_voice(self):
        rows = [_old("sound", "google_translate", "(default)")]

        merged = merge_usage([_in_use("google_translate")], rows, "sound")

        assert _shown(merged) == [("Google Translate", "", "", 5)]

    def test_a_sound_under_the_class_name_goes_to_the_endpoint_with_that_voice(self):
        models = [
            _in_use("custom:home-server", "kokoro-82m", "af_heart"),
            _in_use("custom:other", "vieneu", "an"),
            _in_use("edge_tts", "", "af_heart"),  # never recorded as infer
        ]

        merged = merge_usage(models, [_old("sound", "infer", "af_heart")], "sound")

        assert _shown(merged)[0] == ("home-server", "kokoro-82m", "af_heart", 5)
        assert len(merged) == 3

    @pytest.mark.parametrize(
        ("kind", "provider"),
        [
            ("text", "custom:home-server"),
            ("image", "custom:home-server"),
            ("text", "openrouter"),
        ],
    )
    def test_a_text_or_an_image_goes_to_the_provider_with_that_model(
        self, kind, provider
    ):
        merged = merge_usage(
            [_in_use(provider, "m"), _in_use("gemini", "m")],
            [_old(kind, "openai_compatible", "m")],
            kind,
        )

        assert (merged[0]["provider"], merged[0]["calls"]) == (provider, 5)
        assert len(merged) == 2

    def test_the_endpoint_may_be_one_only_its_newer_calls_list(self):
        rows = [
            _old("text", "openai_compatible", "m", 5),
            _old("text", "custom:home-server", "m", 2),
        ]

        assert _shown(merge_usage([], rows, "text")) == [("home-server", "m", "", 7)]

    def test_with_two_that_match_it_stays_a_row_of_its_own(self):
        models = [
            _in_use("custom:home-server", "kokoro-82m", "af_heart"),
            _in_use("custom:other", "kokoro-82m", "af_heart"),
        ]

        merged = merge_usage(models, [_old("sound", "infer", "af_heart")], "sound")

        assert _shown(merged) == [
            ("Your server (before this version)", "", "af_heart", 5),
            ("home-server", "kokoro-82m", "af_heart", 0),
            ("other", "kokoro-82m", "af_heart", 0),
        ]

    def test_with_none_it_is_named_in_the_learner_s_language(self):
        from omnia.core.language import i18n

        try:
            i18n.set_language("vi")
            (sound,) = merge_usage([], [_old("sound", "infer", "an")], "sound")
            (text,) = merge_usage([], [_old("text", "openai_compatible", "m")], "text")
        finally:
            i18n.set_language("en")

        assert sound["label"] == "Server của bạn (trước phiên bản này)"
        assert text["label"] == "Server hoặc dịch vụ trên mạng (trước phiên bản này)"

    def test_reading_leaves_the_stored_row_as_it_was(self):
        row = _old("sound", "infer", "af_heart")
        before = dict(row)

        merge_usage([_in_use("custom:home-server", "k", "af_heart")], [row], "sound")

        assert row == before


class TestDefaultModels:
    def test_text_and_image_read_active_llm_models(self):
        defaults = default_models(_llm(), TTSSettings(), STTSettings())
        assert defaults["text"] == {
            "provider": "openai",
            "model": "gpt-text",
            "mode": "",
        }
        assert defaults["image"] == {
            "provider": "openai",
            "model": "gpt-image",
            "mode": "",
        }

    def test_sound_reads_active_tts_voice(self):
        tts = TTSSettings(provider="edge_tts", edge_tts=EdgeTTSSettings(voice="v-id"))
        defaults = default_models(_llm(), tts, STTSettings())
        assert defaults["sound"] == {
            "provider": "edge_tts",
            "model": "",
            "mode": "",
            "voice": "v-id",
        }

    def test_sound_reads_a_cloud_voices_own_model(self):
        tts = TTSSettings(provider="openai")
        tts.openai.voice, tts.openai.model = "nova", "gpt-4o-mini-tts"

        defaults = default_models(_llm(), tts, STTSettings())

        assert defaults["sound"] == {
            "provider": "openai",
            "model": "gpt-4o-mini-tts",
            "mode": "",
            "voice": "nova",
        }

    def test_sound_on_an_endpoint_is_its_model_mode_and_voice(self):
        tts = TTSSettings(
            provider="custom:box",
            endpoint_model="kokoro-82m",
            endpoint_mode="gpu",
            endpoint_voice="af_heart",
        )

        defaults = default_models(_llm(), tts, STTSettings())

        assert defaults["sound"] == {
            "provider": "custom:box",
            "model": "kokoro-82m",
            "mode": "gpu",
            "voice": "af_heart",
        }

    @pytest.mark.parametrize(
        "tts",
        [
            TTSSettings(auto_detect_voice=True),
            TTSSettings(
                provider="custom:box", endpoint_voice="x", auto_detect_voice=True
            ),
            TTSSettings(provider="edge_tts", auto_detect_voice=True),
        ],
    )
    def test_sound_on_auto_detect_names_it_as_its_voice(self, tts):
        defaults = default_models(_llm(), tts, STTSettings())

        assert defaults["sound"]["voice"] == AUTO_VOICES

    def test_sound_voiceless_provider_has_blank_model(self):
        # google_translate has no voice field, so the sound default model is blank.
        defaults = default_models(_llm(), TTSSettings(), STTSettings())
        assert defaults["sound"] == {
            "provider": "google_translate",
            "model": "",
            "mode": "",
            "voice": "",
        }

    def test_speech_to_text_is_unset_on_a_fresh_install(self):
        # D5/ADR-075: no implicit provider until the learner chooses one.
        assert default_models(_llm(), TTSSettings(), STTSettings())["stt"] == {
            "provider": "",
            "model": "",
            "mode": "",
        }
        cloud = STTSettings(
            provider="openai", openai=OpenAICompatibleSTTSettings(model="whisper-1")
        )
        assert default_models(_llm(), TTSSettings(), cloud)["stt"] == {
            "provider": "openai",
            "model": "whisper-1",
            "mode": "",
        }


class TestSpeechToTextOptions:
    def test_every_registered_cloud_provider(self):
        from omnia.core.intelligence.providers.stt import available_stt_providers

        options = stt_options()

        assert options["providers"] == list(available_stt_providers())
        assert "openai" in options["offered"] and "groq" in options["offered"]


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
        from omnia.core.components.config.repository import ConfigRepository
        from omnia.core.components.config.storage import ConfigLoader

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

    def test_a_fresh_profiles_default_is_not_set_up_rather_than_active(self):
        """A fresh profile defaults to Vertex with nothing filled in: marking it "active" (and
        then failing to read its balance) opened the AI settings on an error."""
        by_id = {c["id"]: c for c in key_cards(LLMSettings())}

        assert by_id["gemini_vertex"]["active"] is False
        assert by_id["gemini_vertex"]["unset"] is True
        assert by_id["gemini"]["unset"] is False  # not the default: no chip at all

    def test_a_default_with_its_credentials_is_active(self):
        llm = LLMSettings(provider="gemini_vertex")
        llm.gemini_vertex.credentials_path = "/keys/sa.json"

        assert card_state(llm, "gemini_vertex") == {"active": True, "unset": False}

    def test_a_runtime_endpoint_says_nothing_about_a_balance(self):
        from omnia.core.components.config.models import CustomEndpointLLMSettings

        class _Waker:
            def wake(self) -> None: ...

        llm = LLMSettings(
            custom={
                "local": CustomEndpointLLMSettings(base_url="http://h", runtime="x"),
                "box": CustomEndpointLLMSettings(base_url="http://h"),
            }
        )
        wakers.register_runtime_waker(
            "x", _Waker()
        )  # runtime "x" runs on this computer
        try:
            by_id = {c["id"]: c for c in key_cards(llm)}
        finally:
            wakers.unregister_runtime_waker("x")

        assert by_id["custom:local"]["note"] == ""
        assert "no balance" in by_id["custom:box"]["note"]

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
            "info": "",  # an API key says what it is: no ⓘ
            "mode": "",  # only an endpoint's model row has one
        }

    def test_a_field_that_needs_explaining_carries_what_it_means(self):
        from omnia.core.components.config.models import CustomEndpointLLMSettings

        llm = LLMSettings(
            provider="gemini",
            custom={"box": CustomEndpointLLMSettings(base_url="http://h/v1")},
        )
        by_id = {c["id"]: c for c in key_cards(llm)}
        vertex = {f["key"]: f for f in by_id["gemini_vertex"]["fields"]}
        endpoint = {f["key"]: f for f in by_id["custom:box"]["fields"]}

        assert "• The region Vertex AI runs" in vertex["location"]["info"]
        assert "admin_token" not in endpoint  # one key: the server says what it may do
        assert endpoint["stt_model"]["info"]
        assert endpoint["api_key"]["info"] == ""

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


class TestASelfHostedModelIdCanBeEntered:
    """There has to be somewhere to TYPE the model id, or the design is circular.

    A self-hosted endpoint has no curated ids, so the per-field and default-model pickers offer
    only what is already configured — and if they were the only way to configure it, a fresh
    install could never set one. The Keys card is where it is typed.
    """

    def _card(self):
        from omnia.core.components.config.models import LLMSettings

        llm = LLMSettings.parse_obj({"custom": {"mine": {}}})
        return next(c for c in key_cards(llm) if c["id"] == "custom:mine")

    def test_the_text_model_is_a_typed_field(self):
        fields = {f["key"]: f for f in self._card()["fields"]}

        assert (
            "text_model" in fields
        ), "the model id can be picked from a list that only contains itself"
        # "model": still a free-text box (typed), which the page can also fill from the
        # endpoint's own list — see tests/gui/intelligence/settings/test_endpoint_models.py.
        assert fields["text_model"]["type"] == "model"

    def test_the_image_model_is_a_typed_field(self):
        fields = {f["key"]: f for f in self._card()["fields"]}

        assert "image_model" in fields
        assert fields["image_model"]["type"] == "model"

    def test_each_model_row_names_its_kind_the_same_way_everywhere(self):
        from omnia.core.language import i18n

        labels = {f["key"]: f["label"] for f in self._card()["fields"]}
        assert [labels[k] for k in ("stt_model", "tts_model", "embedding_model")] == [
            "Speech model",
            "Sound model",
            "Sentence embedding model",
        ]
        try:
            i18n.set_language("vi")
            vi = {f["key"]: f["label"] for f in self._card()["fields"]}
        finally:
            i18n.set_language("en")
        assert vi["embedding_model"] == "Model nhúng câu (sentence embedding)"

    def test_the_address_and_the_key_are_there_too(self):
        keys = {f["key"] for f in self._card()["fields"]}

        assert {"base_url", "api_key"} <= keys

    def test_a_vendor_card_does_not_grow_model_fields(self):
        """Their ids ARE curated, so a free-text box next to a good list is a way to typo one."""
        from omnia.core.components.config.models import LLMSettings

        gemini = next(c for c in key_cards(LLMSettings()) if c["id"] == "gemini")

        assert "text_model" not in {f["key"] for f in gemini["fields"]}


class TestCentralModels:
    """The rows every profile lists, before any feature adds its own."""

    def test_one_row_per_kind_from_the_central_defaults(self):
        models = central_models(_llm(), TTSSettings())

        assert models == {
            "text": [{**_in_use("openai", "gpt-text"), "label": "OpenAI"}],
            "image": [{**_in_use("openai", "gpt-image"), "label": "OpenAI"}],
            "sound": [{**_in_use("google_translate"), "label": "Google Translate"}],
        }

    def test_the_default_sound_is_the_model_and_the_voice_that_speak(self):
        llm = LLMSettings.parse_obj(
            {"custom": {"home-server": {"tts_model": "kokoro-82m"}}}
        )
        tts = TTSSettings(provider="custom:home-server", endpoint_voice="af_heart")

        assert central_models(llm, tts)["sound"] == [
            {
                **_in_use("custom:home-server", "kokoro-82m", "af_heart"),
                "label": "home-server",
            }
        ]

    def test_an_unset_model_reads_default(self):
        # A new endpoint claims no image model (ADR-022), so there is no id to name.
        llm = LLMSettings.parse_obj({"provider": "custom:gpu", "custom": {"gpu": {}}})

        assert central_models(llm, TTSSettings())["image"][0]["model"] == "(default)"

    def test_a_custom_endpoint_is_named_as_the_recorder_names_it(self):
        llm = LLMSettings.parse_obj({"provider": "custom:gpu", "custom": {"gpu": {}}})

        rows = central_models(llm, TTSSettings())["text"]

        assert rows[0]["provider"] == "custom:gpu"

    def test_and_shown_by_its_label(self):
        llm = LLMSettings.parse_obj({"provider": "custom:gpu", "custom": {"gpu": {}}})

        rows = merge_usage(central_models(llm, TTSSettings())["text"], [], "text")

        assert rows[0]["label"] == "gpu"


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


class TestEndpointModes:
    """An endpoint's model rows carry where it runs each model (ADR-067), and a card at the
    address of this computer's omnia-infer says it is that runtime (ADR-068)."""

    def _llm(self) -> LLMSettings:
        return LLMSettings.parse_obj(
            {
                "custom": {
                    "omnia-infer (local)": {
                        "base_url": "http://127.0.0.1:8771/v1",
                        "runtime": "omnia_infer",
                    },
                    "mine": {
                        "base_url": "http://localhost:8771/v1/",
                        "text_model": "q",
                        "text_mode": "gpu",
                        "stt_model": "w",
                        "stt_mode": "cpu",
                    },
                    "far": {"base_url": "https://gpu.example/v1"},
                }
            }
        )

    def test_each_model_row_carries_its_mode(self):
        cards = {c["id"]: c for c in key_cards(self._llm())}
        fields = {f["key"]: f for f in cards["custom:mine"]["fields"]}

        assert (fields["text_model"]["value"], fields["text_model"]["mode"]) == (
            "q",
            "gpu",
        )
        assert fields["stt_model"]["mode"] == "cpu"
        assert fields["image_model"]["mode"] == ""

    def test_a_card_at_the_local_runtimes_address_says_it_is_that_runtime(self):
        class _Serving:
            def wake(self) -> None: ...

            def serves(self, base_url: str) -> bool:
                return "localhost:8771" in base_url

        wakers.register_runtime_waker("omnia_infer", _Serving())
        try:
            cards = {c["id"]: c for c in key_cards(self._llm())}
        finally:
            wakers.unregister_runtime_waker("omnia_infer")

        assert cards["custom:mine"]["local_runtime"] is True
        assert cards["custom:far"]["local_runtime"] is False
        # An endpoint an older build registered is that runtime too, wherever it points.
        assert cards["custom:omnia-infer (local)"]["local_runtime"] is True
        fields = {f["key"] for f in cards["custom:mine"]["fields"]}
        assert "admin_token" not in fields  # one key, the runtime's own

    def test_with_no_runtime_registered_no_card_claims_to_be_it(self):
        # Not even one carrying an older build's mark: nothing on this machine serves it.
        cards = {c["id"]: c for c in key_cards(self._llm())}

        assert cards["custom:mine"]["local_runtime"] is False
        assert cards["custom:omnia-infer (local)"]["local_runtime"] is False

    def test_the_defaults_carry_an_endpoints_mode(self):
        llm = self._llm()
        llm.provider = "custom:mine"
        stt = STTSettings(
            provider="custom:mine", endpoint_model="w", endpoint_mode="gpu"
        )

        defaults = default_models(llm, TTSSettings(), stt)

        assert defaults["text"] == {
            "provider": "custom:mine",
            "model": "q",
            "mode": "gpu",
        }
        assert defaults["stt"] == {
            "provider": "custom:mine",
            "model": "w",
            "mode": "gpu",
        }
