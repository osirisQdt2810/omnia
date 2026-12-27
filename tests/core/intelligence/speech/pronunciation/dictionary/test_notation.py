"""A packed pronunciation as a learner's dictionary prints it (pure)."""

from __future__ import annotations

import pytest

from omnia.core.intelligence.speech.pronunciation.dictionary.notation import PrintedIpa


class TestPrinted:
    @pytest.mark.parametrize(
        ("sounds", "printed"),
        [
            ("bɪhI!nd", "bɪˈhaɪnd"),
            ("ɛ!kstɹʌ", "ˈɛkstrə"),
            ("ʌkstɹi!m", "əkˈstrim"),
            ("sɪ!ŋɚ", "ˈsɪŋɚ"),
            ("bɚ!nɪŋ", "ˈbɝnɪŋ"),
            ("ʌ,ndɚstæ!nd", "ʌndɚˈstænd"),
        ],
    )
    def test_the_stress_stands_before_its_syllable(self, sounds, printed):
        assert PrintedIpa.of(sounds) == printed

    @pytest.mark.parametrize(
        ("sounds", "printed"), [("ʤʌ!ʤ", "dʒʌdʒ"), ("nW!", "naʊ"), ("ðʌ", "ðə")]
    )
    def test_a_word_of_one_syllable_shows_none(self, sounds, printed):
        assert PrintedIpa.of(sounds) == printed
