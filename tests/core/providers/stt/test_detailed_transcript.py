"""The diagnostic twin of ``transcribe``: words with timing and probability (ADR-016).

A new method, never a new keyword: grading keeps calling ``transcribe``. The local engine asks
its own server for words; every other provider splits its transcript, with no timing and no
probability. HTTP is the conftest fake; the runtime a scripted manager.
"""

from __future__ import annotations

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


class TestDefaultDetailedTranscript:
    def test_a_cloud_provider_splits_its_transcript_with_no_timing(self):
        http = FakeHttpClient(json={"text": "Hello there", "language": "en"})
        provider = OpenAICompatibleSTT(
            "k", "https://h/v1", model="whisper-1", http=http
        )

        detailed = provider.transcribe_detailed(b"RIFF", language="en")

        assert detailed == DetailedTranscript(
            "Hello there",
            (TimedWord("Hello"), TimedWord("there")),
            None,
            "en",
            "whisper-1",
        )
        # The plain request: a cloud API is never asked for a format it may not offer.
        assert http.calls[0][2]["fields"]["response_format"] == "json"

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
        assert fields["word_timestamps"] == "true"
        assert fields["model"] == "small.en"

    def test_grading_requests_stay_exactly_as_they_were(self, tmp_path):
        provider = _local(tmp_path, _DETAILED_REPLY)
        provider.transcribe(b"RIFF", language="en")
        assert "word_timestamps" not in provider._sidecar.http.calls[0][2]["fields"]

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
