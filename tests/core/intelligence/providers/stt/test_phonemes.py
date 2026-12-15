"""``PhonemeTranscript``: a phoneme model's answer, and the symbols it heard."""

from __future__ import annotations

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
