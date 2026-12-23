"""The language a message asks its answer in: only when asked for, the last one winning
(ADR-137)."""

from __future__ import annotations

import pytest

from omnia.core.intelligence.assistant.answering.directives import LanguageRequest
from omnia.core.intelligence.assistant.guard import InjectionDetector

_NORMALISE = InjectionDetector().normalise


class TestAsked:
    @pytest.mark.parametrize(
        ("text", "language"),
        [
            ("What does Audio Speed do? Answer in Vietnamese.", "vi"),
            ("Audio Speed làm gì? Trả lời bằng tiếng Anh nhé", "en"),
            ("translate it to English", "en"),
            ("dịch sang tiếng Việt", "vi"),
            ("answer in Vietnamese, no, translate it into English", "en"),
        ],
    )
    def test_a_verb_of_answering_asks_for_its_language(self, text, language):
        assert LanguageRequest.of(_NORMALISE(text)) == language

    @pytest.mark.parametrize(
        "text",
        [
            "Does Phrase Check work in English?",
            "Phrase Check có kiểm tra câu tiếng Anh không?",
            "What does Audio Speed do?",
            "English",
        ],
    )
    def test_a_language_named_is_not_asked_for(self, text):
        assert LanguageRequest.of(_NORMALISE(text)) == ""


class TestStrip:
    def test_every_language_named_goes_and_the_last_is_kept(self):
        assert LanguageRequest.without("tra loi bang tieng viet") == ("tra loi", "vi")
        assert LanguageRequest.without("english please") == ("please", "en")
        assert LanguageRequest.without("shorter") == ("shorter", "")
