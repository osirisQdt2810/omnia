"""``AlignedStretchSource``: each aligned stretch heard otherwise, in place; nothing put in."""

from __future__ import annotations

from omnia.plugins.reviewing.voice_answer.listening.candidate_sources import (
    AlignedStretchSource,
    HeardTake,
)
from omnia.plugins.reviewing.voice_answer.matching.tokens import FuzzyPhoneticScorer


def _offer(heard: str, *answers: str) -> list[str]:
    source = AlignedStretchSource(answers, FuzzyPhoneticScorer("en"))
    return [candidate.text for candidate in source.offer(HeardTake(heard))]


def test_answer_x_y_z_t_said_x_y_t_heard_x_prime_y_t_offers_x_y_t():
    # "Felt yes zebra then" said without "zebra", "Felt" heard as "Fell".
    assert _offer("Fell yes then.", "Felt yes zebra then.") == ["Felt yes then."]


def test_a_word_left_out_is_never_put_in():
    texts = _offer("Fell yes then.", "Felt yes zebra then.")
    assert not any("zebra" in text for text in texts)


def test_words_said_beyond_the_answer_are_kept():
    assert _offer("Well, fell yes then.", "Felt yes then.") == ["Well, felt yes then."]


def test_the_likeliest_stretch_comes_first_and_none_when_all_is_heard():
    heard = "We looked at the patensy first and the budjet."
    answer = "We looked at the latency first and then the budget."
    assert _offer(heard, answer) == [
        "We looked at the patensy first and the budget.",
        "We looked at the latency first and the budjet.",
    ]
    assert _offer(answer, answer) == []


def test_back_to_back_stretches_are_one_candidate_of_at_most_four_words():
    texts = _offer("Caps dots bards fist eel.", "Cats dogs birds fish eels.")
    assert sorted(texts) == ["Caps dots bards fist eels.", "Cats dogs birds fish eel."]


def test_words_nothing_alike_are_no_stretch():
    assert (
        _offer(
            "I wake up at seven and eat breakfast.",
            "I wake up at seven and have breakfast.",
        )
        == []
    )
