"""The learner's own splitter, held to what it promised."""

from __future__ import annotations

import pytest

from omnia.plugins.reviewing.word_mastery.extraction.items import (
    ItemSplitter,
    PythonSplitter,
)


class _Halves(ItemSplitter):
    def split(self, field: str) -> list[str]:
        return [" a ", "", "b"]


class _Wrong(ItemSplitter):
    def split(self, field: str) -> list[str]:
        return "a, b"  # type: ignore[return-value]


class TestTheWrapper:
    def test_items_trimmed_empty_dropped(self):
        assert PythonSplitter(_Halves()).split("x") == ["a", "b"]

    def test_a_wrong_answer_raises(self):
        with pytest.raises(TypeError):
            PythonSplitter(_Wrong()).split("x")
