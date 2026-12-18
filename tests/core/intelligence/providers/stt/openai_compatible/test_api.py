"""``OpenAICompatibleSTT``'s sounds (ADR-101) and its prompt, sent only to a model that reads
one."""

from __future__ import annotations

import pytest

from omnia.core.intelligence.providers.endpoints.waking.stt import (
    RuntimeWakingSTTProvider,
)
from omnia.core.intelligence.providers.errors import ProviderError
from omnia.core.intelligence.providers.stt.contract import STTProvider, Transcript
from omnia.core.intelligence.providers.stt.openai_compatible.api import (
    OpenAICompatibleSTT,
)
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
