"""``PhonemeAligner``: expected sounds against heard ones (pure)."""

from __future__ import annotations

from omnia.core.intelligence.speech.pronunciation.alignment import (
    EXTRA,
    MATCH,
    MISSING,
    SUBSTITUTED,
)
from omnia.core.intelligence.speech.pronunciation.phonemes import (
    PhonemeAligner,
    PhonemeInventory,
)
from omnia.core.intelligence.speech.pronunciation.phonemes.aligner import MAX_PHONES

INVENTORY = PhonemeInventory()


def _ops(expected: str, heard: str):
    alignment = PhonemeAligner().align(
        INVENTORY.units(expected.split()), INVENTORY.units(heard.split())
    )
    return [
        (p.op, p.expected.key if p.expected else "", p.heard.key if p.heard else "")
        for p in alignment.pairs
    ]


def test_serve_heard_as_stove():
    assert _ops("s ˈɜː v", "s t oʊ v") == [
        (MATCH, "s", "s"),
        (EXTRA, "", "t"),
        (SUBSTITUTED, "ɜː", "oʊ"),
        (MATCH, "v", "v"),
    ]


def test_surf_heard_as_serve():
    assert _ops("s ˈɜː f", "s ɜː v") == [
        (MATCH, "s", "s"),
        (MATCH, "ɜː", "ɜː"),
        (SUBSTITUTED, "f", "v"),
    ]


def test_a_vowel_is_never_paired_with_a_consonant():
    assert sorted(_ops("ɪ", "t")) == [(EXTRA, "", "t"), (MISSING, "ɪ", "")]


def test_all_missing_all_extra_and_empty():
    assert _ops("s ɪ p", "") == [
        (MISSING, "s", ""),
        (MISSING, "ɪ", ""),
        (MISSING, "p", ""),
    ]
    assert _ops("", "s") == [(EXTRA, "", "s")]
    assert _ops("", "") == []


def test_a_tie_prefers_the_diagonal():
    assert [op for op, *_ in _ops("ʃ ɪ p", "ʃ iː p")] == [MATCH, SUBSTITUTED, MATCH]


def test_counts_and_differences():
    alignment = PhonemeAligner().align(
        INVENTORY.units(["s", "ɜː", "v"]), INVENTORY.units(["s", "t", "oʊ", "v"])
    )
    assert (alignment.matched, alignment.expected_count) == (2, 3)
    assert [p.op for p in alignment.differences()] == [EXTRA, SUBSTITUTED]


def test_long_lists_are_cut():
    long = INVENTORY.units(["s"] * (MAX_PHONES + 50))
    assert len(PhonemeAligner().align(long, long).pairs) == MAX_PHONES
