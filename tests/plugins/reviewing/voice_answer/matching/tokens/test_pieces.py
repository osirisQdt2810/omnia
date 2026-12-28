"""A list cut into its words, and a word typed letter for letter."""

from __future__ import annotations

import pytest

from omnia.plugins.reviewing.voice_answer.matching.tokens import pieces, same_spelling


@pytest.mark.parametrize(
    ("text", "words"),
    [
        ("empty,deserted", ("empty", "deserted")),
        (" empty , deserted; Empty ", ("Empty", "deserted")),
        ("get along", ("get along",)),
        (" , ", ()),
    ],
)
def test_the_words_of_a_list(text, words):
    assert pieces(text) == words


@pytest.mark.parametrize(
    ("typed", "same"),
    [
        ("free", True),
        ("  Free. ", True),
        ("fre", False),
        ("freed", False),
        ("frée", False),
        ("", False),
    ],
)
def test_typed_letter_for_letter(typed, same):
    assert same_spelling(typed, "free") is same


def test_spaces_and_a_curly_apostrophe_are_the_same():
    assert same_spelling("don’t  give up", "don't give up")
    assert not same_spelling("dont give up", "don't give up")
