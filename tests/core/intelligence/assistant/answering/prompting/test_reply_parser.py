"""The model's answer read back: sentinels, markers, general paragraphs, scratchpads."""

from __future__ import annotations

import pytest

from omnia.core.intelligence.assistant.answering.prompting import (
    NO_ANSWER,
    OUT_OF_SCOPE,
    ReplyParser,
)


class TestParse:
    @pytest.mark.parametrize(
        "raw,sentinel",
        [
            ("OUT_OF_SCOPE", OUT_OF_SCOPE),
            ("NO_ANSWER\n", NO_ANSWER),
            ("**NO_ANSWER**", NO_ANSWER),
            ("  OUT_OF_SCOPE.\nsomething", OUT_OF_SCOPE),
            ("<think>hmm</think>\nNO_ANSWER", NO_ANSWER),
        ],
    )
    def test_a_sentinel_alone_on_the_first_line_is_a_refusal(self, raw, sentinel):
        reply = ReplyParser().parse(raw)

        assert reply.sentinel == sentinel and reply.paragraphs == ()

    def test_paragraphs_carry_their_markers_in_order_each_once(self):
        reply = ReplyParser().parse(
            "First claim [S1, S3].\n\nSecond [S2][F] and again [S2].\n\nNo marker."
        )

        assert [p.markers for p in reply.paragraphs] == [
            ("S1", "S3"),
            ("S2", "F"),
            (),
        ]

    def test_a_general_paragraph_loses_its_label_and_is_marked(self):
        reply = ReplyParser().parse("[ANKI] Hard shortens the next interval.")

        assert reply.paragraphs[0].general
        assert reply.paragraphs[0].text == "Hard shortens the next interval."

    def test_a_scratchpad_is_never_part_of_the_answer(self):
        reply = ReplyParser().parse("<think>secret plan</think>\n\nIt flips. [S1]")

        assert [p.text for p in reply.paragraphs] == ["It flips. [S1]"]

    def test_garbage_is_one_uncited_paragraph(self):
        reply = ReplyParser().parse("@@@ [S] [X1] ###")

        assert len(reply.paragraphs) == 1 and reply.paragraphs[0].markers == ()


class TestVisible:
    def test_an_open_scratchpad_hides_what_follows(self):
        assert ReplyParser.visible("Hello <think>still thinking") == "Hello "
        assert ReplyParser.visible("<think>a</think>\n\nAnswer") == "Answer"

    def test_the_start_of_a_sentinel_may_still_be_one(self):
        assert ReplyParser.may_be_sentinel("NO_AN")
        assert ReplyParser.may_be_sentinel("**OUT_OF")
        assert not ReplyParser.may_be_sentinel("Auto Flip shows")


class TestRewrite:
    def test_markers_are_written_one_by_one_and_unknown_ones_go(self):
        text = ReplyParser.rewrite_markers(
            "It flips [S1, S9] and pauses [F].", {"S1", "F"}
        )

        assert text == "It flips [S1] and pauses [F]."


class TestOwnKnowledge:
    def test_a_paragraph_marked_as_the_models_own_is_read_without_its_mark(self):
        reply = ReplyParser().parse(
            "It flips. [S1]\n\n[OWN] A verb.\n\n- [OWN] one\n- [OWN] two"
        )

        assert [(p.text, p.own) for p in reply.paragraphs] == [
            ("It flips. [S1]", False),
            ("A verb.", True),
            ("- one\n- two", True),
        ]
