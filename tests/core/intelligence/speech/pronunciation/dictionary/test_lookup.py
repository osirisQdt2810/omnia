"""The pronouncing dictionary: every word is found, whatever its place in the file (pure)."""

from __future__ import annotations

import gzip

import pytest

from omnia.core.intelligence.speech.pronunciation.dictionary import (
    PronouncingDictionary,
)
from omnia.core.intelligence.speech.pronunciation.dictionary.lookup import DATA


class TestTheLookup:
    @pytest.fixture
    def packed(self, tmp_path):
        path = tmp_path / "words.gz"
        # "éa" sorts last by its bytes; "ab" and "abc" share a start.
        lines = "a ʌ A\nab æb\nabc æbk\nzoo zu\néa A\n"
        path.write_bytes(gzip.compress(lines.encode("utf-8")))
        return PronouncingDictionary(path)

    @pytest.mark.parametrize(
        ("word", "said"),
        [
            ("a", ("ʌ", "A")),
            ("ab", ("æb",)),
            ("abc", ("æbk",)),
            ("zoo", ("zu",)),
            ("éa", ("A",)),
        ],
    )
    def test_each_word_is_found(self, packed, word, said):
        assert packed.pronunciations(word) == said

    @pytest.mark.parametrize("word", ["", "aa", "abcd", "b", "zz", "ê", "0"])
    def test_a_word_not_listed_has_none(self, packed, word):
        assert packed.pronunciations(word) == ()


class TestTheShippedDictionary:
    def test_words_from_end_to_end(self):
        words = PronouncingDictionary()

        assert words.pronunciations("ensue") == ("ɪnsu",)
        assert words.pronunciations("a") == ("ʌ", "A")
        assert words.pronunciations("zebra") == ("zibɹʌ",)
        assert words.pronunciations("day") == ("dA",)
        assert words.pronunciations("lobsterpot") == ()

    def test_its_licence_ships_with_it(self):
        licence = DATA.with_name("CMUDICT-LICENSE.txt").read_text("utf-8")

        assert "Carnegie Mellon University" in licence
