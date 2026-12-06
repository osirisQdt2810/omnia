"""The diagnostic twin of ``transcribe``: words with timing and probability (ADR-016).

A new method, never a new keyword: grading keeps calling ``transcribe``. Every OpenAI-compatible
server is asked the protocol's way (``verbose_json`` + word timestamps), the local one included;
a server that refuses the format is asked plainly and its text split. HTTP is the conftest fake;
the runtime a scripted manager.
"""

from __future__ import annotations

import pytest

from omnia.core.providers.errors import ProviderError
from omnia.core.providers.stt import LOCAL_STT_MODELS
from omnia.core.providers.stt.base import (
    DetailedTranscript,
    TimedWord,
    Transcript,
    audio_mime,
)
from omnia.core.providers.stt.faster_whisper import FasterWhisperSTT
from omnia.core.providers.stt.openai_compatible import OpenAICompatibleSTT
from omnia.core.runtime.speech.sidecar import SpeechSidecar
from tests.conftest import FakeHttpClient
from tests.core.providers.stt.test_stt import _FakeManager

#: What the local server answers with word_timestamps on (the shape speech_server builds).
_DETAILED_REPLY = {
    "text": "I taught so.",
    "language": "en",
    "confidence": 0.81,
    "model": "small.en",
    "duration": 1.84,
    "words": [
        {"word": "I", "start": 0.1, "end": 0.22, "probability": 0.98},
        {"word": "taught", "start": 0.22, "end": 0.6, "probability": 0.41},
        {"word": "so.", "start": 0.6, "end": 0.9, "probability": 0.93},
        {"word": "  ", "start": 0.9, "end": 0.9, "probability": 0.1},
    ],
    "segments": [{"start": 0.1, "end": 0.9, "text": "I taught so."}],
}


def _local(tmp_path, reply, model="small.en") -> FasterWhisperSTT:
    sidecar = SpeechSidecar(
        manager=_FakeManager(tmp_path), http=FakeHttpClient(json=reply)
    )
    return FasterWhisperSTT(model=model, sidecar=sidecar)


class TestRemoteDetailedTranscript:
    def test_asks_the_protocols_way_for_word_timestamps(self):
        reply = {
            "text": "Hello there",
            "language": "en",
            "duration": 1.2,
            "words": [
                {"word": "Hello", "start": 0.0, "end": 0.4},
                {"word": "there", "start": 0.4, "end": 0.8},
            ],
            "segments": [{"avg_logprob": -0.1}, {"avg_logprob": -0.3}],
        }
        http = FakeHttpClient(json=reply)
        provider = OpenAICompatibleSTT(
            "k", "https://h/v1", model="whisper-1", http=http
        )

        detailed = provider.transcribe_detailed(b"RIFF", language="en")

        fields = http.calls[0][2]["fields"]
        assert fields["response_format"] == "verbose_json"
        assert fields["timestamp_granularities[]"] == "word"
        # OpenAI sends no probability per word: the words come untinted.
        assert detailed.words == (
            TimedWord("Hello", 0.0, 0.4, None),
            TimedWord("there", 0.4, 0.8, None),
        )
        # No top-level confidence: the segments' mean exp(avg_logprob).
        assert detailed.confidence == 0.823
        assert (detailed.model, detailed.duration) == ("whisper-1", 1.2)

    def test_the_pieces_of_a_hyphenated_word_are_one_word(self):
        """Whisper times " end", "-to", "-end," apart: shown apart, they read "end -to -end"."""
        reply = {
            "text": "an end-to-end test",
            "words": [
                {"word": " an", "start": 0.0, "end": 0.1, "probability": 0.9},
                {"word": " end", "start": 0.1, "end": 0.3, "probability": 0.95},
                {"word": "-to", "start": 0.3, "end": 0.4, "probability": 0.6},
                {"word": "-end,", "start": 0.4, "end": 0.6, "probability": 0.8},
                {"word": " test", "start": 0.6, "end": 0.9, "probability": 0.99},
            ],
        }
        provider = OpenAICompatibleSTT(
            "k", "https://h/v1", http=FakeHttpClient(json=reply)
        )

        words = provider.transcribe_detailed(b"RIFF").words

        assert words == (
            TimedWord("an", 0.0, 0.1, 0.9),
            TimedWord("end-to-end,", 0.1, 0.6, 0.6),  # as sure as its least sure piece
            TimedWord("test", 0.6, 0.9, 0.99),
        )

    def test_a_server_that_marks_no_word_start_lists_whole_words(self):
        reply = {
            "text": "a b",
            "words": [{"word": "a"}, {"word": "-b"}],
        }
        provider = OpenAICompatibleSTT(
            "k", "https://h/v1", http=FakeHttpClient(json=reply)
        )

        assert [w.text for w in provider.transcribe_detailed(b"RIFF").words] == [
            "a",
            "-b",
        ]

    @pytest.mark.parametrize("status", [400, 422])
    def test_a_server_refusing_the_format_is_asked_plainly(self, status):
        class Refusing(FakeHttpClient):
            def post_multipart(self, url, fields, files, *, headers=None):
                self.calls.append(("post_multipart", url, {"fields": fields}, headers))
                if fields["response_format"] == "verbose_json":
                    raise ProviderError(
                        "response_format unsupported", status_code=status
                    )
                return {"text": "Hello there", "language": "en"}

        http = Refusing()
        provider = OpenAICompatibleSTT("k", "https://h/v1", model="gpt-x", http=http)

        detailed = provider.transcribe_detailed(b"RIFF")

        assert [c[2]["fields"]["response_format"] for c in http.calls] == [
            "verbose_json",
            "json",
        ]
        assert detailed == DetailedTranscript(
            "Hello there", (TimedWord("Hello"), TimedWord("there")), None, "en", "gpt-x"
        )

    def test_any_other_failure_is_not_retried(self):
        class Down(FakeHttpClient):
            def post_multipart(self, url, fields, files, *, headers=None):
                self.calls.append(fields)
                raise ProviderError("Network error calling https://h")

        http = Down()
        with pytest.raises(ProviderError, match="Network error"):
            OpenAICompatibleSTT("k", "https://h/v1", http=http).transcribe_detailed(
                b"a"
            )
        assert len(http.calls) == 1

    def test_from_transcript_keeps_confidence_and_language(self):
        detailed = DetailedTranscript.from_transcript(Transcript("a b", 0.5, "vi"), "m")
        assert (detailed.confidence, detailed.language, detailed.model) == (
            0.5,
            "vi",
            "m",
        )
        assert [w.probability for w in detailed.words] == [None, None]


class TestLocalDetailedTranscript:
    def test_asks_its_own_server_for_word_timestamps(self, tmp_path):
        provider = _local(tmp_path, _DETAILED_REPLY)
        provider.transcribe_detailed(b"RIFF", language="en")
        fields = provider._sidecar.http.calls[0][2]["fields"]
        assert fields["response_format"] == "verbose_json"
        assert fields["timestamp_granularities[]"] == "word"
        assert (fields["model"], fields["device"]) == ("small.en", "cpu")

    def test_grading_requests_stay_exactly_as_they_were(self, tmp_path):
        provider = _local(tmp_path, _DETAILED_REPLY)
        provider.transcribe(b"RIFF", language="en")
        fields = provider._sidecar.http.calls[0][2]["fields"]
        assert fields["response_format"] == "json"
        assert "timestamp_granularities[]" not in fields

    def test_reads_each_words_timing_and_probability(self, tmp_path):
        detailed = _local(tmp_path, _DETAILED_REPLY).transcribe_detailed(b"RIFF")
        assert detailed.words == (
            TimedWord("I", 0.1, 0.22, 0.98),
            TimedWord("taught", 0.22, 0.6, 0.41),
            TimedWord("so.", 0.6, 0.9, 0.93),
        )
        assert (detailed.model, detailed.duration, detailed.confidence) == (
            "small.en",
            1.84,
            0.81,
        )

    def test_an_older_server_without_words_falls_back_to_the_split_text(self, tmp_path):
        reply = {"text": "I taught so", "language": "en", "confidence": 0.8}
        detailed = _local(tmp_path, reply, "base.en").transcribe_detailed(b"RIFF")
        assert [w.text for w in detailed.words] == ["I", "taught", "so"]
        assert detailed.words[0].probability is None
        assert detailed.model == "base.en"

    def test_a_malformed_row_value_reads_as_unknown_not_an_error(self, tmp_path):
        reply = {
            "text": "x",
            "words": [{"word": "x", "start": "soon", "end": -1, "probability": 7}],
        }
        (word,) = _local(tmp_path, reply).transcribe_detailed(b"RIFF").words
        assert (word.start, word.end, word.probability) == (None, None, 1.0)

    def test_a_json_boolean_is_not_a_number(self, tmp_path):
        reply = {
            "text": "x",
            "words": [{"word": "x", "start": True, "probability": True}],
        }
        (word,) = _local(tmp_path, reply).transcribe_detailed(b"RIFF").words
        assert (word.start, word.probability) == (None, None)

    def test_the_model_reports_itself(self, tmp_path):
        assert _local(tmp_path, {}, "medium.en").model == "medium.en"


class TestNextSizeUp:
    def test_english_only_stays_english_only_until_large(self):
        assert FasterWhisperSTT.next_size_up("small.en") == "medium.en"
        assert FasterWhisperSTT.next_size_up("medium.en") == "large-v3"
        assert FasterWhisperSTT.next_size_up("small") == "medium"

    def test_nothing_is_larger_than_large(self):
        assert FasterWhisperSTT.next_size_up("large-v3") == ""
        assert FasterWhisperSTT.next_size_up("whisper-1") == ""

    def test_every_step_is_a_size_the_runtime_offers(self):
        from omnia.core.providers.stt.faster_whisper import _NEXT_SIZE_UP

        offered = set(LOCAL_STT_MODELS)
        assert set(_NEXT_SIZE_UP) | set(_NEXT_SIZE_UP.values()) <= offered
        # Every size but the largest has a next one.
        assert set(_NEXT_SIZE_UP) == offered - {"large-v3"}


class TestAudioMime:
    def test_known_extensions(self):
        assert [audio_mime(e) for e in ("mp3", ".WAV", "m4a", "ogg")] == [
            "audio/mpeg",
            "audio/wav",
            "audio/mp4",
            "audio/ogg",
        ]

    def test_an_unknown_one_is_wav(self):
        assert audio_mime("xyz") == "audio/wav"
