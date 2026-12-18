"""What a card expects, as declared, and a spoken answer read against it."""

from __future__ import annotations

import pytest

from omnia.core.reviewer.voice_input.expectation import (
    CHOICE,
    NUMBER,
    ORDER,
    TEXT,
    Expectation,
    Resolution,
)

OPTIONS = ("Paris", "Rome", "Madrid")


class TestADeclaration:
    def test_a_choice_with_its_options(self):
        expectation = Expectation.from_payload(
            {"kind": "choice", "options": list(OPTIONS)}
        )

        assert expectation == Expectation(CHOICE, OPTIONS)

    @pytest.mark.parametrize(
        "payload",
        [
            {"kind": "essay"},
            {"kind": "choice", "options": ["only one"]},
            {"kind": "order", "options": "a||b"},
            {"kind": "choice", "options": [1, 2]},
            {"kind": "choice", "options": [str(n) for n in range(51)]},
        ],
    )
    def test_a_shape_no_page_should_send_is_refused(self, payload):
        with pytest.raises(ValueError):
            Expectation.from_payload(payload)

    def test_a_number_or_text_needs_no_options(self):
        assert Expectation.from_payload({"kind": "number"}).options == ()


class TestReadingAnAnswer:
    def test_a_choice_is_the_option_named(self):
        resolution = Expectation(CHOICE, OPTIONS).resolve("number two", "en")

        assert (resolution.understood, resolution.index) == (True, 1)

    def test_an_order_is_every_line_in_the_order_said(self):
        resolution = Expectation(ORDER, OPTIONS).resolve("ba một hai", "vi")

        assert resolution.sequence == (2, 0, 1)

    def test_a_number_carries_its_value(self):
        resolution = Expectation(NUMBER).resolve("zero point two five", "en")

        assert (resolution.understood, resolution.value) == (True, 0.25)

    @pytest.mark.parametrize(
        ("said", "language"),
        [
            ("forty-two", "en"),
            ("the answer is forty-two", "en"),
            ("it's forty two", "en"),
            ("I think 42", "en"),
            ("bốn mươi hai", "vi"),
            ("đáp án là bốn mươi hai", "vi"),
            ("là bốn mươi hai", "vi"),
            ("tôi nghĩ là 42", "vi"),
        ],
    )
    def test_a_number_said_after_a_lead_in_is_that_number(self, said, language):
        resolution = Expectation(NUMBER).resolve(said, language)

        assert (resolution.understood, resolution.value) == (True, 42.0)

    def test_a_written_number_is_never_split_by_the_lead_in(self):
        resolution = Expectation(NUMBER).resolve("the answer is 0.25", "en")

        assert (resolution.value, resolution.text) == (0.25, "0.25")

    def test_a_word_the_card_declared_is_understood_as_words(self):
        # "True" answers a typed value too; the page reads the words.
        resolution = Expectation(NUMBER, ("true", "false")).resolve(
            "I think True", "en"
        )

        assert (resolution.understood, resolution.value, resolution.text) == (
            True,
            None,
            "True",
        )

    @pytest.mark.parametrize("said", ["the answer is banana", "about forty", "True"])
    def test_words_that_are_no_value_and_no_declared_word_are_asked_again(self, said):
        # Not understood: the voice says how to answer and listens again, rather than the
        # card checking a sentence and failing it.
        assert not Expectation(NUMBER).resolve(said, "en").understood

    def test_text_is_the_words(self):
        assert Expectation(TEXT).resolve("bonjour", "fr").text == "bonjour"

    @pytest.mark.parametrize("kind", [CHOICE, ORDER, NUMBER, TEXT])
    def test_nothing_said_is_understood_as_i_dont_know(self, kind):
        resolution = Expectation(kind, OPTIONS).resolve("", "en")

        assert (resolution.understood, resolution.dont_know) == (True, True)

    @pytest.mark.parametrize("said", ["I don't know", "skip", "zero", "không biết"])
    def test_i_dont_know_said_is_the_same(self, said):
        assert Expectation(ORDER, OPTIONS).resolve(said, "en").dont_know
        assert Expectation(CHOICE, OPTIONS).resolve(said, "en").dont_know

    def test_an_option_called_like_i_dont_know_can_be_picked(self):
        resolution = Expectation(CHOICE, ("give in", "pass", "hand over")).resolve(
            "pass", "en"
        )

        assert (resolution.dont_know, resolution.index) == (False, 1)

    def test_words_that_fit_nothing_are_not_understood(self):
        assert not Expectation(CHOICE, OPTIONS).resolve("banana", "en").understood
        assert not Expectation(ORDER, OPTIONS).resolve("three one", "en").understood


class TestWhatThePageGets:
    def test_its_keys(self):
        detail = Resolution(CHOICE, "B", understood=True, index=1).detail()

        assert detail == {
            "kind": "choice",
            "understood": True,
            "dont_know": False,
            "index": 1,
            "sequence": [],
            "value": None,
            "partial": False,
            "again": False,
            "answer": "B",
        }


class TestAnAnswerSaidOverSeveralTakes:
    """A text with ``until`` words: only a take ending with one of them closes the answer."""

    UNTIL = Expectation(TEXT, until=("next", "done"))

    def test_the_closing_words_are_declared_as_single_lower_case_words(self):
        expectation = Expectation.from_payload(
            {"kind": "text", "until": ["Next", "done", "next"]}
        )

        assert expectation.until == ("next", "done")

    @pytest.mark.parametrize(
        "payload",
        [
            {"kind": "choice", "options": ["a", "b"], "until": ["next"]},
            {"kind": "text", "until": "next"},
            {"kind": "text", "until": ["next part"]},
            {"kind": "text", "until": [7]},
            {"kind": "text", "until": ["w"] * 9},
        ],
    )
    def test_until_on_anything_but_single_words_of_a_text_is_refused(self, payload):
        with pytest.raises(ValueError):
            Expectation.from_payload(payload)

    def test_a_take_ending_with_a_closing_word_closes_the_answer_without_it(self):
        resolution = self.UNTIL.resolve("We cache the hot keys, next.", "en")

        assert (resolution.understood, resolution.partial) == (True, False)
        assert resolution.text == "We cache the hot keys"

    def test_done_closes_it_too(self):
        assert self.UNTIL.resolve("that is all. Done", "en").text == "that is all."

    def test_the_closing_word_alone_closes_an_answer_said_before(self):
        resolution = self.UNTIL.resolve("Next", "en")

        assert (resolution.understood, resolution.text) == (True, "")
        assert not resolution.dont_know

    def test_a_take_without_one_is_partial(self):
        resolution = self.UNTIL.resolve("so the next step is the cache", "en")

        assert (resolution.understood, resolution.partial) == (False, True)
        assert resolution.text == "so the next step is the cache"

    def test_nothing_said_is_a_pause_not_a_skip(self):
        resolution = self.UNTIL.resolve("", "en")

        assert (resolution.partial, resolution.dont_know) == (True, False)

    def test_i_dont_know_closes_it_as_the_pages_own(self):
        resolution = self.UNTIL.resolve("I don't know", "en")

        assert (resolution.understood, resolution.dont_know) == (True, True)

    def test_every_take_says_the_page_takes_another(self):
        for said in ("", "so far", "that is it, next", "I don't know"):
            assert self.UNTIL.resolve(said, "en").again
        assert not Expectation(TEXT).resolve("whole", "en").again

    def test_without_until_a_text_take_is_the_whole_answer(self):
        assert Expectation(TEXT).resolve("so the next", "en").understood
