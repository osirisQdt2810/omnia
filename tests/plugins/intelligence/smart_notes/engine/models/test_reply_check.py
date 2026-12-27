"""``ReplyCheck``: a model's own thinking is told from an answer."""

from __future__ import annotations

import pytest

from omnia.plugins.intelligence.smart_notes.engine.models import ReplyCheck


class TestReplyCheck:
    @pytest.mark.parametrize(
        "reply",
        [
            "<think>The learner needs a noun.</think> kettle",
            "Please provide the word and the sentence you would like me to analyze.",
            "Please provide the `kettle` so I can identify the part of speech.",
            "I cannot fulfill this request. The word is a noun.",
            "I need to write one natural everyday sentence with the word.",
            'boil water -> Wait, rule 5 says "no adjective".',
            "/ˈkɒtəl/ (Wait, the prompt asks for General American) /ˈkɑːtəl/",
            "It is hot. Let's re-evaluate. The target word is a noun.",
        ],
    )
    def test_thinking_is_found(self, reply):
        assert ReplyCheck().is_thinking(reply)

    @pytest.mark.parametrize(
        "reply",
        [
            "Wait, the kettle is still hot!",
            "Actually, let me check the timetable again.",
            "Let's look at the map before we go.",
            "Please provide your signature at the bottom of the form.",
            "The instructions say that you should shake the bottle first.",
            "The prompt asks for a password.",
            "I need to write a letter to my landlord.",
            "This is the final version of the poster.",
            "<ul><li>put the kettle on: đun nước</li></ul>",
            "",
        ],
    )
    def test_ordinary_english_passes(self, reply):
        assert not ReplyCheck().is_thinking(reply)

    def test_a_long_talk_with_itself_is_thinking_without_naming_the_task(self):
        reply = "Wait, that is not it. Actually, let me check again. kettle -> pot. "

        assert not ReplyCheck().is_thinking(reply)
        assert ReplyCheck().is_thinking(reply + "It could be a pot or a pan. " * 15)
