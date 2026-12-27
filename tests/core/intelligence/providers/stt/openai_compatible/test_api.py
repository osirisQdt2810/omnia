"""``OpenAICompatibleSTT``'s sounds (ADR-101) and its prompt, sent only to a model that reads
one."""

from __future__ import annotations

import json

import pytest

from omnia.core.intelligence.providers.endpoints.waking.stt import (
    RuntimeWakingSTTProvider,
)
from omnia.core.intelligence.providers.errors import ProviderError
from omnia.core.intelligence.providers.stt.openai_compatible.api import (
    OpenAICompatibleSTT,
)
from omnia.core.intelligence.providers.stt.provider import STTProvider, Transcript
from tests.conftest import FakeHttpClient

PHONEMES = {
    "task": "transcribe",
    "text": "s t oʊ v",
    "model": "wav2vec2-phonemes-large",
    "duration": 0.6,
    "phoneme_inventory": "espeak-ipa",
    "reference_inventory": "cmudict-ipa",
    "reference_phonemes": [
        {"word": "serve", "phonemes": ["s", "ˈɜː", "v"]},
        {"word": "Anki", "phonemes": []},
    ],
    "phonemes": [
        {"phoneme": "s", "start": 0.0, "end": 0.08, "probability": 0.9},
        {"phoneme": "t", "start": 0.08, "end": 0.12, "probability": 1.4},
        {"phoneme": "oʊ", "start": 0.12, "end": 0.3},
        {"phoneme": "v", "start": -1, "end": 0.4, "probability": 0.7},
    ],
}


def _uploads(http):
    return [call[2]["fields"] for call in http.calls if call[0] == "post_multipart"]


class TestSounds:
    def _provider(self, reply):
        http = FakeHttpClient(json=reply)
        return (
            OpenAICompatibleSTT(
                "k", "https://h/v1", "wav2vec2-phonemes-large", http=http
            ),
            http,
        )

    def test_it_asks_for_verbose_json_with_the_reference_and_never_a_prompt(self):
        provider, http = self._provider(PHONEMES)

        provider.with_prompt("serve").transcribe_phonemes(
            b"a", language="en", reference="  serve   Anki "
        )

        (fields,) = _uploads(http)
        assert fields["response_format"] == "verbose_json"
        assert fields["reference_text"] == "serve Anki"
        assert fields["language"] == "en" and "prompt" not in fields
        assert not any(call[0] == "get_json" for call in http.calls)

    def test_the_reply_becomes_timed_sounds_and_the_reference_s_words(self):
        provider, _http = self._provider(PHONEMES)

        transcript = provider.transcribe_phonemes(b"a", reference="serve Anki")

        assert transcript.heard == ("s", "t", "oʊ", "v")
        assert transcript.phonemes[1].probability == 1.0  # held to 0-1
        assert transcript.phonemes[3].start is None  # a negative time is no time
        assert [(w.word, w.phonemes) for w in transcript.reference] == [
            ("serve", ("s", "ˈɜː", "v")),
            ("Anki", ()),
        ]
        assert (transcript.inventory, transcript.reference_inventory) == (
            "espeak-ipa",
            "cmudict-ipa",
        )
        assert (transcript.model, transcript.duration) == (
            "wav2vec2-phonemes-large",
            0.6,
        )

    def test_without_timed_phonemes_the_text_is_split(self):
        provider, _http = self._provider(
            {"text": "s ɜː v", "phoneme_inventory": "gruut-ipa"}
        )
        transcript = provider.transcribe_phonemes(b"a")
        assert transcript.heard == ("s", "ɜː", "v") and transcript.reference == ()
        assert transcript.reference_inventory == "gruut-ipa"

    def test_a_reply_with_neither_timed_phonemes_nor_text_heard_nothing(self):
        provider, _http = self._provider({"phoneme_inventory": "espeak-ipa"})
        transcript = provider.transcribe_phonemes(b"a")
        assert transcript.heard == () and transcript.inventory == "espeak-ipa"

    @pytest.mark.parametrize(
        "reply, said",
        [
            ({"text": "serve", "words": []}, "hears words"),
            ({"text": "serve"}, "1.2"),
        ],
    )
    def test_a_word_model_or_an_older_server_says_so(self, reply, said):
        provider, _http = self._provider(reply)
        with pytest.raises(ProviderError, match=said):
            provider.transcribe_phonemes(b"a")

    def test_the_interface_s_default_refuses(self):
        class _Words(STTProvider):
            def transcribe(self, audio, *, mime="audio/wav", language=""):
                return Transcript("x")

        with pytest.raises(ProviderError, match="hears words"):
            _Words().transcribe_phonemes(b"a")

    def test_the_waking_provider_wakes_then_forwards(self):
        woken = []
        provider, _http = self._provider(PHONEMES)
        waker = type("W", (), {"wake": lambda self: woken.append(1)})()

        transcript = RuntimeWakingSTTProvider(provider, waker).transcribe_phonemes(
            b"a", reference="serve"
        )

        assert woken == [1] and transcript.heard[0] == "s"


class TestPromptOnlyWhereItIsRead:
    def _run(self, row, model="parakeet-tdt-0.6b-v2"):
        def responder(method, url, body, headers):
            if method == "get_json":
                if isinstance(row, Exception):
                    raise row
                return row
            return {"text": "Serve.", "model": model}

        http = FakeHttpClient(responder=responder)
        provider = OpenAICompatibleSTT("k", "https://h/v1", model, http=http)
        prompted = provider.with_prompt("Expected word: surf.")
        prompted.transcribe(b"a")
        prompted.transcribe_detailed(b"a")
        return http

    @pytest.mark.parametrize(
        "row, sent",
        [
            ({"id": "m", "capabilities": ["word_timestamps"]}, False),
            ({"id": "m", "capabilities": []}, False),
            ({"id": "m", "capabilities": ["prompt", "word_timestamps"]}, True),
            ({"id": "m"}, True),  # a server that lists no capabilities: as before
        ],
    )
    def test_a_listed_model_gets_a_prompt_only_when_it_reads_one(self, row, sent):
        http = self._run(row)
        assert all(("prompt" in fields) is sent for fields in _uploads(http))
        asked = [call for call in http.calls if call[0] == "get_json"]
        assert len(asked) == 1  # once per server and model
        assert asked[0][1] == "https://h/v1/models/parakeet-tdt-0.6b-v2"

    def test_a_server_that_cannot_be_asked_is_sent_the_prompt_and_asked_again(self):
        http = self._run(ProviderError("down", status_code=404))
        assert all("prompt" in fields for fields in _uploads(http))
        assert len([call for call in http.calls if call[0] == "get_json"]) == 2

    def test_no_prompt_asks_nothing(self):
        http = FakeHttpClient(json={"text": "x"})
        OpenAICompatibleSTT("k", "https://h/v1", http=http).transcribe(b"a")
        assert not any(call[0] == "get_json" for call in http.calls)


def _take_wav(before=1.5, speech=0.6, after=3.0, rate=44100):
    import io
    import math
    import wave

    frames = bytearray()
    for i in range(int(rate * (before + speech + after))):
        t = i / rate
        value = (
            int(5000 * math.sin(2 * math.pi * 300 * t))
            if before <= t < before + speech
            else 0
        )
        frames += value.to_bytes(2, "little", signed=True)
    out = io.BytesIO()
    with wave.open(out, "wb") as handle:
        handle.setnchannels(1)
        handle.setsampwidth(2)
        handle.setframerate(rate)
        handle.writeframes(bytes(frames))
    return out.getvalue()


def _files(http):
    return [
        call[2]["files"]["file"] for call in http.calls if call[0] == "post_multipart"
    ]


class TestSmallUpload:
    """A take goes as small FLAC; a server that refuses FLAC gets WAV, remembered."""

    def test_a_recorded_take_is_sent_as_small_flac(self):
        take = _take_wav()
        http = FakeHttpClient(json={"text": "surf"})

        OpenAICompatibleSTT(
            "k", "https://h/v1", "whisper-large-v3", http=http
        ).transcribe(take)

        (sent,) = _files(http)
        assert (sent.filename, sent.content_type) == ("audio.flac", "audio/flac")
        assert len(sent.data) < len(take) / 10

    def test_a_server_that_refuses_flac_gets_the_take_as_wav_from_then_on(self):
        def responder(method, url, fields, headers):
            sent = http.calls[-1][2]["files"]["file"]
            if sent.content_type == "audio/flac":
                raise ProviderError("cannot decode", status_code=400)
            return {"text": "surf"}

        http = FakeHttpClient(responder=responder)
        provider = OpenAICompatibleSTT("k", "https://h/v1", "whisper-1", http=http)

        assert provider.transcribe(_take_wav()).text == "surf"
        assert provider.transcribe(_take_wav(after=2.0)).text == "surf"

        assert [f.content_type for f in _files(http)] == [
            "audio/flac",
            "audio/wav",
            "audio/wav",
        ]

    def test_a_refusal_wav_does_not_cure_is_the_server_s_error_and_not_remembered(self):
        def responder(method, url, fields, headers):
            raise ProviderError("bad model", status_code=400)

        http = FakeHttpClient(responder=responder)
        provider = OpenAICompatibleSTT("k", "https://h/v1", "whisper-1", http=http)

        with pytest.raises(ProviderError, match="bad model"):
            provider.transcribe(_take_wav())
        with pytest.raises(ProviderError):
            provider.transcribe(_take_wav())

        assert [f.content_type for f in _files(http)][2] == "audio/flac"

    def test_word_timings_are_in_the_take_s_own_time(self):
        reply = {
            "text": "surf",
            "duration": 1.7,
            "words": [{"word": " surf", "start": 0.6, "end": 1.1, "probability": 0.9}],
        }
        http = FakeHttpClient(json=reply)
        provider = OpenAICompatibleSTT(
            "k", "https://h/v1", "whisper-large-v3", http=http
        )

        detailed = provider.transcribe_detailed(_take_wav(before=1.5))

        assert detailed.words[0].start == pytest.approx(0.6 + 0.9, abs=0.02)
        assert detailed.duration == pytest.approx(5.1, abs=0.01)

    def test_a_take_of_its_wav_header_alone_is_never_sent(self):
        import io
        import wave

        out = io.BytesIO()
        with wave.open(out, "wb") as handle:
            handle.setnchannels(1)
            handle.setsampwidth(2)
            handle.setframerate(44100)
        http = FakeHttpClient(json={"text": "surf"})

        with pytest.raises(ProviderError, match="no recorded audio"):
            OpenAICompatibleSTT("k", "https://h/v1", http=http).transcribe(
                out.getvalue()
            )
        assert http.calls == []


def _refused(said: str) -> ProviderError:
    body = json.dumps({"error": {"message": said}}).encode()
    return ProviderError(f"HTTP 400: {said}", status_code=400, body=body)


class TestWavOnlyForARefusalOfTheAudio:
    """WAV, the largest upload, is sent again only when the FLAC itself was refused."""

    @staticmethod
    def _provider(refuse):
        def responder(method, url, fields, headers):
            sent = http.calls[-1][2]["files"]["file"]
            refusal = refuse(fields, sent.content_type)
            if refusal is not None:
                raise refusal
            return {"text": "surf", "words": [{"word": " surf", "start": 0.1}]}

        http = FakeHttpClient(responder=responder)
        return OpenAICompatibleSTT("k", "https://h/v1", "whisper-1", http=http), http

    def test_a_server_refusing_the_word_timings_field_is_never_sent_wav(self):
        def refuse(fields, content_type):
            if "timestamp_granularities[]" in fields:
                return _refused("timestamp_granularities is not supported")
            return None

        provider, http = self._provider(refuse)

        assert provider.transcribe_detailed(_take_wav()).text == "surf"
        assert [f.content_type for f in _files(http)] == ["audio/flac", "audio/flac"]

    def test_a_refusal_naming_the_audio_is_sent_again_as_wav_with_its_fields(self):
        def refuse(fields, content_type):
            if content_type == "audio/flac":
                return _refused("Invalid file format. Supported formats: wav, mp3")
            return None

        provider, http = self._provider(refuse)

        detailed = provider.transcribe_detailed(_take_wav())

        assert [w.text for w in detailed.words] == ["surf"]
        assert [f.content_type for f in _files(http)] == ["audio/flac", "audio/wav"]

    def test_a_plain_request_still_refused_is_the_flac_s_fault(self):
        def refuse(fields, content_type):
            if content_type == "audio/flac":
                return _refused("bad request")
            return None

        provider, http = self._provider(refuse)

        assert provider.transcribe_detailed(_take_wav()).text == "surf"
        assert [f.content_type for f in _files(http)] == [
            "audio/flac",  # with the word timings' fields: they may be what it refused
            "audio/flac",  # plain, refused still: it is the FLAC
            "audio/wav",
        ]


class TestLoadingEarly:
    """``warm``: a server of the learner's own loads its model before the first take."""

    @staticmethod
    def _warm(provider: str, **reply) -> FakeHttpClient:
        http = FakeHttpClient(**reply)
        OpenAICompatibleSTT.from_config(
            {
                "provider": provider,
                "api_key": "k",
                "base_url": "https://voice.example.com/v1",
                "model": "whisper-small",
            },
            http,
        ).warm()
        return http

    def test_ones_own_server_gets_one_short_request(self):
        http = self._warm("openai_compatible", json={"text": ""})

        ((_kind, url, sent, _headers),) = http.calls
        assert url.endswith("/audio/transcriptions")
        assert sent["fields"]["model"] == "whisper-small"

    @pytest.mark.parametrize("cloud", ["openai", "groq"])
    def test_a_cloud_service_is_never_sent_a_sound_nobody_said(self, cloud):
        assert self._warm(cloud, json={"text": ""}).calls == []

    def test_a_server_that_refuses_is_no_error(self):
        def refuse(*_args, **_kwargs):
            raise ProviderError("busy", status_code=503)

        self._warm("openai_compatible", responder=refuse)
