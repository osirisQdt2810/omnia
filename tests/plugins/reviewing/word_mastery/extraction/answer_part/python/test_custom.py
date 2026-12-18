"""The learner's own picker, held to what it promised."""

from __future__ import annotations

import pytest

from omnia.plugins.reviewing.word_mastery.extraction.answer_part import (
    AnswerPicker,
    PythonPicker,
)


class _Upper(AnswerPicker):
    def pick(self, item: str) -> str | None:
        return item.upper() if item else None


class _Number(AnswerPicker):
    def pick(self, item: str) -> str | None:
        return 3  # type: ignore[return-value]


class TestTheWrapper:
    def test_a_string_or_none(self):
        assert PythonPicker(_Upper()).pick(" rally ") == "RALLY"
        assert PythonPicker(_Upper()).pick("") is None

    def test_a_wrong_answer_raises(self):
        with pytest.raises(TypeError):
            PythonPicker(_Number()).pick("x")
