"""``SoundComparison``: the differences by word, worded in English and Vietnamese (pure)."""

from __future__ import annotations

import pytest

from omnia.core.intelligence.providers.stt.phonemes import (
    PhonemeTranscript,
    TimedPhoneme,
    WordPhonemes,
)
from omnia.core.intelligence.speech.pronunciation.alignment import (
    EXTRA,
    MISSING,
    SUBSTITUTED,
)
from omnia.core.intelligence.speech.pronunciation.phonemes import (
    SoundComparison,
    SoundDiff,
)
from omnia.core.language.i18n import set_language


def _transcript(
    heard: str,
    *words: tuple[str, tuple[str, ...]],
    inventory="espeak-ipa",
    reference_inventory="",
):
    return PhonemeTranscript(
        tuple(TimedPhoneme(s) for s in heard.split()),
        tuple(WordPhonemes(w, p) for w, p in words),
        inventory,
        reference_inventory,
    )


def test_the_differences_fall_in_their_word():
    check = SoundComparison().compare(
        _transcript("ð ə s t oʊ v", ("the", ("ð", "ə")), ("serve", ("s", "ˈɜː", "v")))
    )

    the, serve = check.words
    assert (the.word, the.expected, the.heard, the.diffs) == (
        "the",
        ("ð", "ə"),
        ("ð", "ə"),
        (),
    )
    assert serve.heard == ("s", "t", "oʊ", "v")
    assert [(d.op, d.expected, d.heard) for d in serve.diffs] == [
        (EXTRA, "", "t"),
        (SUBSTITUTED, "ɜː", "oʊ"),
    ]
    assert check.heard == ("ð", "ə", "s", "t", "oʊ", "v")


def test_an_unknown_word_is_shown_and_left_out():
    check = SoundComparison().compare(
        _transcript("s ɜː v", ("Anki", ()), ("serve", ("s", "ɜː", "v")))
    )
    anki, serve = check.words
    assert not anki.known and anki.diffs == ()
    assert serve.known and serve.diffs == ()


def test_an_extra_sound_before_any_word_belongs_to_the_first():
    (row,) = (
        SoundComparison().compare(_transcript("ə s iː", ("see", ("s", "iː")))).words
    )
    assert [(d.op, d.heard) for d in row.diffs] == [(EXTRA, "ə")]


def test_each_side_is_read_in_its_own_alphabet():
    check = SoundComparison().compare(
        _transcript(
            "k ɑɹ",
            ("car", ("k", "ˈɑː", "ɹ")),
            inventory="gruut-ipa",
            reference_inventory="cmudict-ipa",
        )
    )
    assert check.diffs == ()


@pytest.mark.parametrize(
    "language, lines",
    [
        ("en", ["/ɜː/ heard as /oʊ/", "/t/ not heard", "extra /t/"]),
        ("vi", ["/ɜː/ nghe thành /oʊ/", "không nghe thấy /t/", "thừa /t/"]),
    ],
)
def test_each_difference_is_a_sentence(language, lines):
    set_language(language)
    try:
        diffs = [
            SoundDiff(SUBSTITUTED, "ɜː", "oʊ", "serve"),
            SoundDiff(MISSING, "t", "", "x"),
            SoundDiff(EXTRA, "", "t", "x"),
        ]
        assert [d.sentence() for d in diffs] == lines
    finally:
        set_language("en")
