"""A model's context window (``providers/llm/context_window.py``): reading, the table, scaling."""

from __future__ import annotations

import pytest

from omnia.core.intelligence.providers.llm import ContextWindow, LLMProvider
from tests.conftest import FakeLLMProvider


class TestReadingNumbers:
    def test_positive_numbers_are_kept(self):
        assert ContextWindow.of(8192, 1024) == ContextWindow(8192, 1024)

    @pytest.mark.parametrize("value", [None, 0, -5, "8192", True, [1]])
    def test_anything_else_reads_as_unknown(self, value):
        window = ContextWindow.of(value, value)

        assert window == ContextWindow() and not window.known


class TestPublished:
    @pytest.mark.parametrize(
        ("model", "expected"),
        [
            ("gpt-4o-mini", ContextWindow(128_000, 16_384)),
            ("openai/gpt-4o", ContextWindow(128_000, 16_384)),
            ("gpt-4.1-nano", ContextWindow(1_047_576, 32_768)),
            ("o1-mini", ContextWindow(128_000, 65_536)),
            ("gemini-3.6-flash", ContextWindow(1_048_576, 65_536)),
            ("gemini-2.0-flash-001", ContextWindow(1_048_576, 8_192)),
        ],
    )
    def test_the_longest_matching_prefix_answers(self, model, expected):
        assert ContextWindow.published(model) == expected

    @pytest.mark.parametrize("model", ["qwen3-4b", "llama3", ""])
    def test_a_model_no_vendor_publishes_is_unknown(self, model):
        assert not ContextWindow.published(model).known

    def test_the_provider_default_is_the_published_table(self):
        provider: LLMProvider = FakeLLMProvider()

        assert provider.context_window("gpt-4o") == ContextWindow(128_000, 16_384)
        assert not provider.context_window().known


class TestScale:
    def test_an_unknown_window_keeps_the_budget(self):
        assert ContextWindow().scale(8192, 1000) == 1.0

    def test_the_assumed_window_keeps_it(self):
        assert ContextWindow(8192).scale(8192, 1000) == 1.0

    def test_a_smaller_window_shrinks_it_by_its_room_not_its_size(self):
        scale = ContextWindow(4096).scale(8192, 1000)

        assert scale == pytest.approx(3096 / 7192)
        assert scale < 0.5

    def test_a_larger_window_grows_it_at_most_twice(self):
        assert ContextWindow(16384).scale(8192, 1000) == ContextWindow.MAX_GROWTH
        assert ContextWindow(1_048_576).scale(8192, 1000) == ContextWindow.MAX_GROWTH
        assert ContextWindow(12000).scale(8192, 1000) == pytest.approx(11000 / 7192)
