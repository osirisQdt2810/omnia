"""``PhonemeTranscript``: a phoneme model's answer, and the symbols it heard."""

from __future__ import annotations

import pytest

from omnia.core.intelligence.providers.stt.phonemes import (
    PhonemeTranscript,
    TimedPhoneme,
    WordPhonemes,
)


def test_the_heard_symbols_in_order():
    transcript = PhonemeTranscript(
        (TimedPhoneme("s", 0.0, 0.1), TimedPhoneme("oʊ")),
        (WordPhonemes("so", ("s", "oʊ")),),
    )
    assert transcript.heard == ("s", "oʊ")
    assert transcript.reference[0].phonemes == ("s", "oʊ")


def test_a_word_the_g2p_does_not_know_has_no_sounds():
    assert WordPhonemes("Anki").phonemes == ()


class TestPhonemeModels:
    """A model id that names phonemes hears sounds only (ADR-101)."""

    @pytest.mark.parametrize(
        ("model_id", "sounds_only"),
        [
            ("wav2vec2-phonemes-large", True),
            ("wav2vec2-phonemes-base", True),
            ("Phoneme-Recogniser", True),
            ("whisper-small.en", False),
            ("parakeet-tdt-0.6b-v2", False),
            ("", False),
        ],
    )
    def test_the_id_says_it(self, model_id, sounds_only):
        from omnia.core.intelligence.providers.stt import PhonemeModels

        assert PhonemeModels.hears_sounds_only(model_id) is sounds_only
