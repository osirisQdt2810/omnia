"""The diagnostic twin of ``transcribe``: words with timing and probability (ADR-016).

A new method, never a new keyword: grading keeps calling ``transcribe``. Every OpenAI-compatible
server is asked the protocol's way (``verbose_json`` + word timestamps); a server that refuses
the format is asked plainly and its text split. HTTP is the conftest fake.
"""

from __future__ import annotations

import pytest

from omnia.core.intelligence.providers.errors import ProviderError
from omnia.core.intelligence.providers.stt.contract import (
    DetailedTranscript,
    TimedWord,
    Transcript,
    audio_mime,
)
from omnia.core.intelligence.providers.stt.openai_compatible.api import (
    OpenAICompatibleSTT,
)
from tests.conftest import FakeHttpClient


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
