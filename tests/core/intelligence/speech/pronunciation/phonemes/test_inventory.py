"""``PhonemeInventory``: an alphabet's symbols as broad IPA (pure)."""

from __future__ import annotations

import pytest

from omnia.core.intelligence.speech.pronunciation.phonemes import (
    Phone,
    PhonemeInventory,
)


@pytest.mark.parametrize(
    "symbol, keys",
    [
        ("ˈɜː", ("ɜː",)),  # stress dropped, length kept
        ("ˌeɪ", ("eɪ",)),
        ("t͡ʃ", ("tʃ",)),  # tie bar joined
        ("ɝ", ("ɜː",)),
        ("ɚ", ("ə",)),
        ("ɾ", ("t",)),
        ("r", ("ɹ",)),
        ("ɑːɹ", ("ɑː", "ɹ")),  # one symbol, two sounds
        ("əl", ("ə", "l")),
        ("ˈ", ()),  # a mark alone is no sound
        ("ʕ", ("ʕ",)),  # unknown symbols are kept
    ],
)
def test_each_symbol_s_broad_sounds(symbol, keys):
    assert PhonemeInventory().keys(symbol) == keys


def test_the_gruut_alphabet_maps_its_own_symbols():
    assert PhonemeInventory("gruut-ipa").keys("ɹ̩") == ("ə",)
    assert PhonemeInventory("gruut-ipa").keys("ɑɹ") == ("ɑː", "ɹ")


def test_units_keep_their_word_and_source():
    units = PhonemeInventory().units(["k", "ˈɑːɹ"], word=2)
    assert units == (
        Phone("k", "k", 2, 0),
        Phone("ˈɑːɹ", "ɑː", 2, 1),
        Phone("ˈɑːɹ", "ɹ", 2, 1),
    )
