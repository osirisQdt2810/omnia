"""Expected against heard, word by word: tokens, the edit path, and what it reports (pure)."""

from __future__ import annotations

from omnia.core.intelligence.providers.stt.contract import TimedWord
from omnia.core.intelligence.speech.pronunciation import (
    EXTRA,
    MATCH,
    MISSING,
    SUBSTITUTED,
    SpokenWords,
    WordAligner,
)


def _ops(expected: str, heard: str, language: str = "en") -> list[tuple]:
    words = SpokenWords(language)
    alignment = WordAligner(words).align(words.of_text(expected), words.of_text(heard))
    return [
        (
            pair.op,
            pair.expected.text if pair.expected else "",
            pair.heard.text if pair.heard else "",
        )
        for pair in alignment.pairs
    ]


class TestSpokenWords:
    def test_case_and_punctuation_do_not_count(self):
        words = SpokenWords()
        assert [token.key for token in words.of_text("Well, it's TWO o’clock.")] == [
            "well",
            "it's",
            "two",
            "o'clock",
        ]

    def test_a_hyphenated_word_is_two_words_as_it_is_said(self):
        assert [t.text for t in SpokenWords().of_text("well-known")] == [
            "well",
            "known",
        ]

    def test_a_decimal_stays_one_word(self):
        assert [t.text for t in SpokenWords().of_text("about 0.25 left")] == [
            "about",
            "0.25",
            "left",
        ]

    def test_a_number_in_words_is_the_same_word_as_its_digits(self):
        words = SpokenWords()
        two, digit = words.of_text("two")[0], words.of_text("2")[0]
        assert words.same(two, digit)
        assert not words.same(two, words.of_text("3")[0])

    def test_transcript_tokens_keep_their_word_index_and_probability(self):
        tokens = SpokenWords().of_words(
            [
                TimedWord("Hello,", 0.0, 0.4, 0.9),
                TimedWord("well-known", probability=0.4),
            ]
        )
        assert [(t.text, t.source, t.probability) for t in tokens] == [
            ("Hello", 0, 0.9),
            ("well", 1, 0.4),
            ("known", 1, 0.4),
        ]


class TestWordAligner:
    def test_the_same_words_all_match(self):
        assert {op for op, _e, _h in _ops("I thought so", "i thought so.")} == {MATCH}

    def test_a_word_heard_as_another_is_one_substitution(self):
        assert _ops("I thought so", "I taught so") == [
            (MATCH, "I", "I"),
            (SUBSTITUTED, "thought", "taught"),
            (MATCH, "so", "so"),
        ]

    def test_a_word_not_said_is_missing(self):
        assert _ops("pay off in the long run", "pay off in long run")[3] == (
            MISSING,
            "the",
            "",
        )

    def test_a_word_said_beyond_the_answer_is_extra(self):
        assert _ops("good morning", "good good morning").count((EXTRA, "", "good")) == 1

    def test_nothing_heard_is_every_word_missing(self):
        assert _ops("one two", "") == [(MISSING, "one", ""), (MISSING, "two", "")]

    def test_digits_against_words_match(self):
        assert _ops("I have 2 cats", "I have two cats")[2][0] == MATCH

    def test_mismatched_names_the_expected_positions(self):
        words = SpokenWords()
        alignment = WordAligner(words).align(
            words.of_text("a b c d"), words.of_text("a x c")
        )
        assert alignment.mismatched() == {1, 3}
        assert alignment.matched == 2
        assert alignment.expected_count == 4

    def test_a_long_answer_is_cut_rather_than_refused(self):
        words = SpokenWords()
        text = " ".join(["word"] * 900)
        alignment = WordAligner(words).align(words.of_text(text), words.of_text(text))
        assert alignment.expected_count == 400
