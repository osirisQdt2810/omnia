"""``PhoneFeatures``: near sounds are nearer than unrelated ones (pure)."""

from __future__ import annotations

from omnia.core.intelligence.speech.pronunciation.phonemes import PhoneFeatures

FEATURES = PhoneFeatures()


def test_vowels_and_consonants():
    assert FEATURES.is_vowel("ɜː") and FEATURES.is_vowel("oʊ")
    assert not FEATURES.is_vowel("t") and not FEATURES.is_vowel("ʃ")


def test_the_same_sound_is_zero_and_classes_never_meet():
    assert FEATURES.distance("ɪ", "ɪ") == 0.0
    assert FEATURES.distance("ɪ", "t") == 1.0
    assert FEATURES.distance("ʕ", "t") == 1.0


def test_near_sounds_are_nearer():
    assert FEATURES.distance("iː", "ɪ") < FEATURES.distance("iː", "ɑː")  # sheep/ship
    assert FEATURES.distance("θ", "t") < FEATURES.distance("θ", "m")  # thought/taught
    assert FEATURES.distance("s", "z") < FEATURES.distance("s", "k")  # voicing only
    assert 0 < FEATURES.distance("ɜː", "oʊ") < 1


def test_a_swap_costs_less_than_an_edit_the_nearer_the_less():
    assert FEATURES.swap("ɪ", "ɪ") == 0.0
    assert 0.4 < FEATURES.swap("əʊ", "oʊ") < FEATURES.swap("iː", "ɑː") <= 0.9
    assert 0.4 < FEATURES.swap("s", "z") < FEATURES.swap("s", "m") <= 0.9
