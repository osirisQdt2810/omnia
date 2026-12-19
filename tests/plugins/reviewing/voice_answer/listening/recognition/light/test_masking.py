"""The answer, its key phrases and their word forms hidden as "…"."""

from __future__ import annotations

from omnia.plugins.reviewing.voice_answer.listening.recognition.light import AnswerMask


def test_a_word_form_of_the_answer_is_masked():
    assert AnswerMask(["pounce"]).mask("The cat pounced on the mouse.") == (
        "The cat … on the mouse."
    )


def test_a_phrase_is_masked_where_its_words_follow_one_another():
    mask = AnswerMask(["in the long run"])
    assert (
        mask.mask("It pays off in the long run, they say.")
        == "It pays off …, they say."
    )
    assert mask.mask("In the run, the long way.") == "In the run, the long way."


def test_a_run_of_masked_words_is_one_mask_and_case_is_ignored():
    assert AnswerMask(["knitting", "needle"]).mask("A Knitting Needle broke.") == (
        "A … broke."
    )


def test_a_text_that_is_only_the_answer_hides_all():
    mask = AnswerMask(["pounce"])
    assert mask.hides_all("Pounces!") and not mask.hides_all("The cat pounces.")


def test_first_is_where_a_term_first_occurs():
    mask = AnswerMask(["pounce"])
    assert mask.first("Ready to pounce, it pounced.") == 9
    assert mask.first("The cat sat still.") is None
