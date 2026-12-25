"""The everyday words an answer is hidden among: unlike it, and the same each time."""

from __future__ import annotations

import pytest

from omnia.plugins.reviewing.voice_answer.listening.recognition.among_words.distractors import (
    WORDS,
    Distractors,
)


def test_the_same_answer_gets_the_same_words_in_the_same_order():
    first = Distractors().beside(("pounce",), 3)

    assert len(set(first)) == 3 and set(first) <= set(WORDS)
    assert first == Distractors().beside(("Pounce",), 3)
    assert first != Distractors().beside(("leap",), 3)


@pytest.mark.parametrize(
    ("answer", "near"),
    [
        ("garden", "garden"),
        ("candles", "candle"),
        ("riven", "river"),
        ("windy", "window"),
    ],
)
def test_a_word_near_the_answer_is_never_beside_it(answer, near):
    every = Distractors().beside((answer,), len(WORDS))

    assert near not in every and len(every) >= 30


def test_no_accepted_answer_is_beside_another():
    every = Distractors().beside(("pounce", "tiger", "zebra"), len(WORDS))

    assert not {"tiger", "zebra"} & set(every)


def test_too_few_unlike_words_give_what_there_is():
    assert Distractors(("river", "zebra")).beside(("river",), 3) == ["zebra"]
