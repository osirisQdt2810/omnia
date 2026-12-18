"""A long answer as the parts it is asked in (:class:`AnswerParts`)."""

from __future__ import annotations

import pytest

from omnia.plugins.samples.sample.interview_speaking.step_through.answer import (
    AnswerParts,
    Part,
)
from omnia.plugins.samples.sample.interview_speaking.step_through.answer.parts import (
    sentences,
)

PARTS = (
    "Without a cache, every read hits the database. || "
    "<b>The catch is</b> staleness: a cached price can be old. ||  || "
    "That's why, in checkout, we read the price from the database."
)
LONG = (
    "We put a cache in front of the catalogue. Reads drop from 40 ms to 2 ms at p99. "
    "The catch is staleness, so prices are read from the database at checkout. "
    "We also expire every entry after five minutes, which bounds how old a price can be. "
    "Finally, we watch the hit rate and alert when it falls under ninety percent."
)


class TestTheParts:
    def test_parts_split_by_bars_as_plain_text_blank_ones_dropped(self):
        parts = AnswerParts.of(PARTS, "whatever")

        assert [p.text for p in parts.parts] == [
            "Without a cache, every read hits the database.",
            "The catch is staleness: a cached price can be old.",
            "That's why, in checkout, we read the price from the database.",
        ]
        assert parts.stepped and len(parts) == 3

    def test_a_long_answer_without_parts_is_cut_into_sentence_groups(self):
        parts = AnswerParts.of("", LONG)

        assert parts.stepped
        assert " ".join(p.text for p in parts.parts) == LONG
        assert all(p.words >= 10 for p in parts.parts)

    def test_a_short_answer_is_asked_whole(self):
        assert not AnswerParts.of("", "I want to own a product end to end.").stepped
        assert not AnswerParts.of("only one part", "short").stepped

    @pytest.mark.parametrize("answer_format", ["cloze", "number", "pick", "MC"])
    def test_a_gap_or_a_pick_is_never_stepped(self, answer_format):
        assert not AnswerParts.of(PARTS, LONG, answer_format=answer_format).stepped

    def test_each_part_says_its_own_key_phrases(self):
        parts = AnswerParts.of(PARTS, "", "Database || staleness || p99")

        assert [p.key_phrases for p in parts.parts] == [
            ("Database",),
            ("staleness",),
            ("Database",),
        ]

    def test_weights_are_words(self):
        parts = AnswerParts.of("one two three || four five", "")

        assert parts.weights == (3, 2)


class TestSentences:
    def test_a_stop_before_a_space_ends_a_sentence_not_a_decimal(self):
        assert sentences("p99 is 3.5 ms. Then “we stop.” Done") == [
            "p99 is 3.5 ms.",
            "Then “we stop.”",
            "Done",
        ]

    def test_a_parts_first_sentence(self):
        assert Part(0, "First point. Second one.").first_sentence == "First point."
        assert Part(0, "No stop at all").first_sentence == "No stop at all"
