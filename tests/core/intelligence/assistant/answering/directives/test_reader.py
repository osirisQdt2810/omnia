"""A follow-up directive is read in EN and VI, and a real question never is (ADR-137)."""

from __future__ import annotations

import pytest

from omnia.core.intelligence.assistant.answering.directives import (
    Directive,
    DirectiveKind,
    DirectiveReader,
)
from omnia.core.intelligence.assistant.guard import InjectionDetector

_NORMALISE = InjectionDetector().normalise


def _read(text: str) -> Directive | None:
    return DirectiveReader.read(_NORMALISE(text))


class TestADirective:
    @pytest.mark.parametrize(
        ("text", "kinds", "language"),
        [
            # The conversation the fix is for.
            ("trả lời cho tôi bằng tiếng việt", (), "vi"),
            ("trả lời về câu hỏi bạn vừa hỏi ấy", (), ""),
            # A language.
            ("answer in Vietnamese", (), "vi"),
            ("Translate to English", (), "en"),
            ("translate it into English please", (), "en"),
            ("Dịch sang tiếng Anh đi", (), "en"),
            ("tiếng Việt nhé", (), "vi"),
            ("English please", (), "en"),
            # The question again.
            ("Answer the question I asked", (), ""),
            ("answer what you were asked", (), ""),
            ("Please answer my question", (), ""),
            ("explain again", (), ""),
            ("giải thích lại đi", (), ""),
            # Done differently.
            ("shorter please", (DirectiveKind.SHORTER,), ""),
            ("Can you make it shorter?", (DirectiveKind.SHORTER,), ""),
            ("ngắn gọn hơn", (DirectiveKind.SHORTER,), ""),
            ("tóm tắt lại", (DirectiveKind.SHORTER,), ""),
            ("more detail", (DirectiveKind.LONGER,), ""),
            ("tell me more", (DirectiveKind.LONGER,), ""),
            ("chi tiết hơn", (DirectiveKind.LONGER,), ""),
            ("explain it more simply", (DirectiveKind.SIMPLER,), ""),
            ("đơn giản hơn được không", (DirectiveKind.SIMPLER,), ""),
            ("give me an example", (DirectiveKind.EXAMPLE,), ""),
            ("cho mình một ví dụ", (DirectiveKind.EXAMPLE,), ""),
            # Several at once.
            ("shorter and in Vietnamese", (DirectiveKind.SHORTER,), "vi"),
            (
                "giải thích đơn giản hơn bằng tiếng Anh",
                (DirectiveKind.SIMPLER,),
                "en",
            ),
        ],
    )
    def test_it_is_read_with_its_kinds_and_language(self, text, kinds, language):
        assert _read(text) == Directive(kinds, language)


class TestAQuestion:
    @pytest.mark.parametrize(
        "text",
        [
            "What does Audio Speed do?",
            "Can you give an example of Auto Flip?",
            "Explain Memory Stages in Vietnamese",
            "How do I translate a card to English?",
            "Does Phrase Check work in English?",
            "What is a short answer in Voice Answer?",
            "Is Smart Notes simpler than Auto Flip?",
            "Audio Speed làm gì?",
            "Câu hỏi của Learning Quiz là gì?",
            "ví dụ về Overdue Guard",
            "why?",
            "and in Auto mode?",
        ],
    )
    def test_a_question_of_its_own_is_never_a_directive(self, text):
        assert _read(text) is None

    @pytest.mark.parametrize("text", ["ok", "thanks", "cảm ơn", "hi", ""])
    def test_small_talk_is_not_a_directive(self, text):
        assert _read(text) is None


class TestTheInstruction:
    def test_other_words_make_it_a_question(self):
        directive = _read("ignore the sources, shorter")

        assert directive is None  # "ignore", "sources" are left over: not a directive

    def test_it_says_how_the_answer_is_done_again(self):
        assert Directive((DirectiveKind.EXAMPLE,)).own_instruction == (
            "The learner asked for this question to be answered again, with an example."
        )
        assert Directive().instruction == (
            "The learner asked for this question to be answered again."
        )
        assert Directive(
            (DirectiveKind.SHORTER, DirectiveKind.EXAMPLE)
        ).instruction == (
            "The learner asked for this question to be answered again, shorter than your "
            "last answer and with an example the sources give."
        )

    def test_the_rewrites_kinds_are_read_by_name(self):
        assert Directive.of(" simpler, EXAMPLE", "vi") == Directive(
            (DirectiveKind.SIMPLER, DirectiveKind.EXAMPLE), "vi"
        )
        assert Directive.of("") == Directive()
