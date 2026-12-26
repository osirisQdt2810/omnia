"""TTS provider tests — fake and real, in one file.

Layers:
1. ``TestSplitText`` / ``TestTTSFactory`` — pure logic + error paths (no config needed).
2. ``TestTTSProviderWiring`` — request wiring built from the REAL config with a FakeHttpClient
   injected (offline, no quota → UNMARKED); asserts real configured values + auth, not
   fabricated keys. Skips an unconfigured / non-HTTP provider.
   ``TestGoogleCloudLanguageCode`` — offline regression that a voice's own language drives the
   request's ``languageCode`` (the playground HTTP-400 bug).
3. ``TTSProviderContract`` + ``TestFakeTTSContract`` — the structural contract (fake context).
4. ONE real suite PER provider (``Test<Provider>RealTTS``) — the contract + a VALID-audio check
   (magic bytes per ``audio_ext`` + a real, non-trivial size), run against that provider built
   from the real config. Keyless ones (google_translate, edge_tts) run by default; the
   keyed/cloud ones carry ``@pytest.mark.tts``.

Real paths read the actual config, auto-skip with a clear reason when they can't run (no creds,
no package, no native runner), and ``xfail`` on a quota/rate/transient limit — never a fake pass.
"""

from __future__ import annotations

import base64

import pytest

from omnia.core.intelligence.providers import (
    ProviderError,
    available_tts_providers_requiring_api,
    create_tts_provider,
)
from omnia.core.intelligence.providers.token_source import StaticTokenSource
from omnia.core.intelligence.providers.tts.edge import EdgeTTS
from omnia.core.intelligence.providers.tts.google_cloud.api import GoogleCloudTTS
from omnia.core.intelligence.providers.tts.google_translate.api import split_text
from omnia.core.intelligence.providers.tts.provider import TTSProvider, TTSVoice
from tests.conftest import (
    FakeHttpClient,
    FakeTTSProvider,
    assert_valid_audio,
    call_or_xfail,
    real_tts_provider_for_or_skip,
    real_tts_subsection_or_skip,
)

# TTS providers that talk HTTP (so a FakeHttpClient can stand in for the network). edge_tts
# (websocket) and piper (subprocess) have no HTTP wiring and are excluded from wiring tests.
_HTTP_TTS = (
    "google_translate",
    "openai",
    "openrouter",
    "openai_compatible",
    "google_cloud",
)


def _tts_wiring_route(_method, url, _body, _headers):
    """Canned responder for OFFLINE TTS wiring across HTTP provider shapes (no network)."""
    if "oauth2.googleapis.com" in url or url.endswith("/token"):
        return {"access_token": "wiring-token", "expires_in": 3600}
    if "texttospeech.googleapis.com" in url:
        return {"audioContent": base64.b64encode(b"AUDIO").decode()}
    return b"AUDIO"  # gtts GET / openai POST-for-bytes


# --- 1. pure logic + error paths -------------------------------------------------------
class TestSplitText:
    def test_split_text_empty(self):
        assert split_text("") == []
        assert split_text("   ") == []

    def test_split_text_groups_words_under_limit(self):
        chunks = split_text("a b c d e", max_chars=3)
        assert all(len(c) <= 3 for c in chunks)
        assert chunks == ["a b", "c d", "e"]

    def test_split_text_hard_splits_long_word(self):
        assert split_text("abcdefgh", max_chars=3) == ["abc", "def", "gh"]


class TestTTSFactory:
    def test_factory_default_is_free_provider(self):
        assert create_tts_provider({}).name == "google_translate"

    def test_factory_unknown_raises(self):
        with pytest.raises(ProviderError):
            create_tts_provider({"provider": "nope"})

    def test_openai_tts_empty_key_raises(self):
        # The empty string is THE case under test (blank/misconfigured key), not a placeholder.
        with pytest.raises(ProviderError):
            create_tts_provider({"provider": "openai", "api_key": ""})


class TestEdgeListVoices:
    """EdgeTTS.list_voices: curated seed offline; refresh parses the manifest + merges (no net)."""

    _FAKE_MANIFEST = [
        {
            "ShortName": "ja-JP-NanamiNeural",
            "Locale": "ja-JP",
            "FriendlyName": "Microsoft Nanami Online (Natural) - Japanese (Japan)",
            "Gender": "Female",
        },
        {
            "ShortName": "zh-CN-NewVoiceNeural",  # a voice NOT in the curated seed
            "Locale": "zh-CN",
            "Gender": "Male",
        },
        {"Locale": "en-US"},  # no ShortName → skipped
    ]

    def _http(self):
        import json

        return FakeHttpClient(data=json.dumps(self._FAKE_MANIFEST).encode("utf-8"))

    def test_no_refresh_returns_curated_seed_without_network(self):
        http = self._http()
        voices = EdgeTTS.list_voices(http)
        # Offline path: the curated seed, no HTTP call.
        assert all(isinstance(v, TTSVoice) for v in voices)
        assert any(v.voice == "vi-VN-HoaiMyNeural" for v in voices)
        assert http.calls == []

    def test_refresh_parses_and_merges_over_the_seed(self):
        http = self._http()
        voices = EdgeTTS.list_voices(http, refresh=True)
        by_id = {v.voice: v for v in voices}
        # The fetched voice (not in the seed) is added, normalized to a TTSVoice.
        new = by_id["zh-CN-NewVoiceNeural"]
        assert (new.provider, new.lang_code, new.language, new.gender) == (
            "edge_tts",
            "zh",
            "zh-CN",
            "Male",
        )
        # The fetched ja voice overrides the seed's ja entry (FriendlyName → name).
        assert by_id["ja-JP-NanamiNeural"].name.startswith("Microsoft Nanami")
        # Seed-only voices (no fetched counterpart) are kept.
        assert "vi-VN-HoaiMyNeural" in by_id

    def test_refresh_hits_the_manifest_url(self):
        http = self._http()
        EdgeTTS.list_voices(http, refresh=True)
        _, url, _params, _headers = http.calls[0]
        assert "voices/list" in url and "trustedclienttoken=" in url

    def test_refresh_non_array_response_raises(self):
        http = FakeHttpClient(data=b'{"not": "an array"}')
        with pytest.raises(ProviderError):
            EdgeTTS.list_voices(http, refresh=True)


class TestEdgeCuratedVoices:
    """The Edge seed is what "Random voice (<Language>)" picks from, with no user in the loop.

    So every language needs two voices to pick between, and every id must be one Edge serves:
    a stale id would silently fail its share of a language's notes.
    """

    _EDGE_PREFIX = {"no": "nb"}  # Norwegian's voices are Bokmål ones

    def test_every_language_but_french_has_two_voices(self):
        by_lang: dict[str, set[str]] = {}
        for voice in EdgeTTS.CURATED_VOICES:
            by_lang.setdefault(voice.lang_code, set()).add(voice.voice)

        # French is the deliberate exception: Microsoft serves different fr-FR voices by region,
        # so it keeps its one voice and is never offered a random choice.
        single = {lang for lang, ids in by_lang.items() if len(ids) < 2}
        assert single == {"fr"}, by_lang
        assert {"vi-VN-HoaiMyNeural", "vi-VN-NamMinhNeural"} <= by_lang["vi"]

    def test_ids_are_unique(self):
        ids = [voice.voice for voice in EdgeTTS.CURATED_VOICES]

        assert len(ids) == len(set(ids))

    def test_each_id_belongs_to_its_language(self):
        for voice in [*EdgeTTS.CURATED_VOICES, *EdgeTTS.MORE_VOICES]:
            prefix = self._EDGE_PREFIX.get(voice.lang_code, voice.lang_code)
            assert voice.voice.startswith(f"{prefix}-"), voice

    @pytest.mark.integration
    @pytest.mark.live_endpoint
    def test_every_id_is_in_the_live_manifest(self):
        from omnia.core.system.network.transport import DEFAULT_HTTP_CLIENT

        try:
            live = {v.voice for v in EdgeTTS._fetch_voices(DEFAULT_HTTP_CLIENT)}
        except ProviderError as exc:
            pytest.skip(f"Edge voices/list unreachable: {exc}")

        # Only voices a random choice can land on must be served: a language with one curated
        # voice is never picked automatically (and the manifest differs by region — the fr-FR
        # voices served from the US and from Asia do not overlap).
        by_lang: dict[str, list[str]] = {}
        for voice in EdgeTTS.CURATED_VOICES:
            by_lang.setdefault(voice.lang_code, []).append(voice.voice)
        missing = [
            v for ids in by_lang.values() if len(ids) >= 2 for v in ids if v not in live
        ]
        assert missing == []
        # The others are picked by hand and may be missing in a region, not all of them at once.
        assert {v.voice for v in EdgeTTS.MORE_VOICES} & live


class TestTheVoicesAPickerOffers:
    """More than the curated ones, which stay as they are: a random voice picks among those."""

    def test_edge_offers_english_by_country_beside_its_curated_voices(self):
        from omnia.core.intelligence.providers import tts

        offered = [v.voice for v in tts.offered_voices("edge_tts")]
        curated = [v.voice for v in tts.voices_for("edge_tts")]

        assert offered[: len(curated)] == curated
        assert {"en-GB-HollieNeural", "en-US-AvaNeural"} <= set(offered) - set(curated)
        assert len(offered) == len(set(offered))

    def test_a_provider_with_no_more_offers_its_curated_ones(self):
        from omnia.core.intelligence.providers import tts

        assert tts.offered_voices("google_cloud") == tts.voices_for("google_cloud")


class TestAggregatedVoices:
    """The tts-package aggregation is the single voice source (no concrete-provider import)."""

    def test_aggregated_voices_groups_by_provider_tag(self):
        from omnia.core.intelligence.providers import tts

        voices = tts.aggregated_voices()
        # Curated seeds from each provider, keyed by the voice's own provider tag.
        assert voices["edge_tts"] and voices["openai"]
        assert all(isinstance(v, TTSVoice) for v in voices["edge_tts"])
        # google_translate is language-only — it contributes no named voices.
        assert "google_translate" not in voices

    def test_voices_for_reads_the_aggregation(self):
        from omnia.core.intelligence.providers import tts

        assert tts.voices_for("google_translate") == []
        assert any(v.voice == "vi-VN-HoaiMyNeural" for v in tts.voices_for("edge_tts"))

    def test_refresh_voices_is_provider_agnostic(self):
        # Provider-agnostic: refresh_voices fetches via the FAKE http for whichever providers
        # can fetch (edge_tts), curated for the rest — no concrete-provider import here.
        import json

        from omnia.core.intelligence.providers import tts

        manifest = [
            {"ShortName": "de-DE-NewNeural", "Locale": "de-DE", "Gender": "Male"}
        ]
        http = FakeHttpClient(data=json.dumps(manifest).encode("utf-8"))
        refreshed = tts.refresh_voices(http)
        # edge_tts got the fetched voice merged in; openai stayed on its curated seed.
        assert any(v.voice == "de-DE-NewNeural" for v in refreshed["edge_tts"])
        assert refreshed["openai"] == tts.voices_for("openai")


# --- 2. wiring, built from the REAL config (fake transport, offline) -------------------
class TestTTSProviderWiring:
    """Per-provider HTTP wiring built from the REAL config with a FakeHttpClient injected — no
    network call (offline → UNMARKED), asserting against the actual config (no fabricated
    keys). Skips a provider that isn't configured.
    """

    @pytest.mark.parametrize("provider", _HTTP_TTS)
    def test_makes_request_with_correct_auth(self, provider):
        http = FakeHttpClient(responder=_tts_wiring_route)
        tts = real_tts_provider_for_or_skip(provider, http=http)
        sub = real_tts_subsection_or_skip(provider)
        audio = tts.synthesize("hello world", lang="en")
        assert audio  # response parsed to bytes
        model_calls = [c for c in http.calls if "oauth2.googleapis.com" not in c[1]]
        assert model_calls, "no transport request was made"
        _m, url, _b, headers = model_calls[-1]
        if provider in available_tts_providers_requiring_api():
            # keyed/cloud: authenticates via a header, and the secret never leaks into the URL.
            assert any(
                k.lower() in ("authorization", "x-goog-api-key") for k in headers
            )
            secret = getattr(sub, "api_key", "")
            if secret:
                assert secret not in url


class TestGoogleCloudLanguageCode:
    """Regression for the playground HTTP 400: a Google Cloud voice name encodes its OWN
    language ("vi-VN-Neural2-A" → "vi-VN"); the request's ``languageCode`` MUST match it, or
    Google rejects it ("Requested language code 'en-US' doesn't match the voice…"). The voice
    wins over a mismatched configured/detected ``lang``. Offline (fake transport) so it runs in
    the default bucket and guards the fix forever.
    """

    def _synth_voice_params(self, voice, *, lang=None, language_code="", cfg_lang="en"):
        http = FakeHttpClient(responder=_tts_wiring_route)
        provider = GoogleCloudTTS(
            token_source=StaticTokenSource("tok"),
            lang=cfg_lang,
            voice=voice,
            language_code=language_code,
            http=http,
        )
        provider.synthesize("xin chào", lang=lang)
        call = [c for c in http.calls if "texttospeech" in c[1]][-1]
        return call[2]["voice"]  # the request body's voice params

    def test_language_code_is_derived_from_a_configured_voice(self):
        # The exact playground scenario: vi-VN voice, lang defaults to "en" → must send vi-VN.
        params = self._synth_voice_params("vi-VN-Neural2-A", lang="en")
        assert params["languageCode"] == "vi-VN"
        assert params["name"] == "vi-VN-Neural2-A"

    def test_voice_language_wins_over_explicit_language_code(self):
        # An explicit language_code that disagrees with the voice would 400 at Google — the
        # voice's own language must override it.
        params = self._synth_voice_params(
            "vi-VN-Wavenet-B", lang="en", language_code="en-US"
        )
        assert params["languageCode"] == "vi-VN"

    def test_falls_back_to_lang_when_no_voice(self):
        # With no voice pinned, the requested/configured language is used (mapped to BCP-47).
        params = self._synth_voice_params("", lang="vi")
        assert params["languageCode"] == "vi-VN"
        assert "name" not in params

    def test_unknown_lang_derives_bcp47_not_en_us(self):
        # Regression: an unknown 2-letter code must derive a plausible BCP-47 ("fr" -> "fr-FR"),
        # never silently default to en-US (which would speak the wrong language).
        params = self._synth_voice_params("", lang="fr")
        assert params["languageCode"] == "fr-FR"


# --- 3. structural contract (fake + real) ----------------------------------------------
class TTSProviderContract:
    """Abstract contract: the shared assertions a :class:`TTSProvider` must satisfy.

    Concrete subclasses supply the CONTEXT via the ``tts`` fixture. Not named ``Test*`` so
    pytest does not collect it directly.
    """

    @pytest.fixture
    def tts(self) -> TTSProvider:
        raise NotImplementedError

    def tts_speed(self):
        """The central pace every field falls back to; 1.0 is the voice's own."""
        return 1.0

    def test_is_a_tts_provider(self, tts):
        assert isinstance(tts, TTSProvider)
        assert isinstance(tts.name, str) and tts.name

    def test_synthesize_returns_nonempty_audio(self, tts):
        audio = call_or_xfail(tts.synthesize, "hello world", lang="en")
        assert isinstance(audio, (bytes, bytearray)) and len(audio) > 0


class TestFakeTTSContract(TTSProviderContract):
    """The contract against a canned provider — always runs, no quota."""

    @pytest.fixture
    def tts(self) -> TTSProvider:
        return FakeTTSProvider()

    def tts_speed(self):
        """The central pace every field falls back to; 1.0 is the voice's own."""
        return 1.0


# --- 4. ONE real suite PER TTS provider ------------------------------------------------
# Each provider gets its OWN class (a failure is attributed to that provider by name, and the
# whole TTS layer is exercised "for all providers" as the user asked): the structural contract
# + a VALID-audio assertion (magic bytes + a real, non-trivial size — not merely non-empty).
# Keyless/offline providers (google_translate, edge_tts, piper) run in the DEFAULT bucket; the
# keyed/cloud ones carry ``@pytest.mark.tts``. Every class auto-skips (with a clear reason) when
# it can't run here — no creds, no package, no native runner — never a fake pass.
class _RealTTSProviderSuite(TTSProviderContract):
    """Shared body for the per-provider real suites. ``PROVIDER`` is set by each subclass; the
    leading underscore keeps pytest from collecting this base directly.
    """

    PROVIDER: str = ""

    @pytest.fixture
    def tts(self) -> TTSProvider:
        return real_tts_provider_for_or_skip(self.PROVIDER)

    def tts_speed(self):
        """The central pace every field falls back to; 1.0 is the voice's own."""
        return 1.0

    def test_synthesizes_valid_audio(self, tts):
        audio = call_or_xfail(
            tts.synthesize, "Hello, this is a real speech test.", lang="en"
        )
        assert_valid_audio(audio, tts.audio_ext)


# Keyless / free — run by default (no API, no key); these are the "không có llm" path.
@pytest.mark.live_endpoint
class TestGoogleTranslateRealTTS(_RealTTSProviderSuite):
    PROVIDER = "google_translate"


@pytest.mark.live_endpoint
class TestEdgeRealTTS(_RealTTSProviderSuite):
    PROVIDER = "edge_tts"


# Keyed / cloud — marked ``tts`` (network + creds); these are the "có llm/credentials" path.
@pytest.mark.tts
class TestGoogleCloudRealTTS(_RealTTSProviderSuite):
    PROVIDER = "google_cloud"


@pytest.mark.tts
class TestOpenAIRealTTS(_RealTTSProviderSuite):
    PROVIDER = "openai"


@pytest.mark.tts
class TestOpenRouterRealTTS(_RealTTSProviderSuite):
    PROVIDER = "openrouter"


@pytest.mark.tts
class TestOpenAICompatibleRealTTS(_RealTTSProviderSuite):
    PROVIDER = "openai_compatible"


class TestVoiceLabel:
    def test_every_part_is_joined(self):
        voice = TTSVoice("edge", "v", "Vietnamese", "HoaiMy", "Female")

        assert voice.label == "Vietnamese · HoaiMy · Female"

    def test_an_empty_part_leaves_no_stray_separator(self):
        assert TTSVoice("infer", "af_heart", "", "af_heart", "").label == "af_heart"
        assert TTSVoice("infer", "v", "English", "v", "").label == "English · v"
