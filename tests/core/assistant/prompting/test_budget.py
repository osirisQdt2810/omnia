"""A smaller budget for a local model than for a cloud one; what counts as local."""

from __future__ import annotations

import pytest

from omnia.core.assistant.prompting import ContextBudget


class TestBudgets:
    def test_local_is_small_and_has_no_general_anki(self):
        budget = ContextBudget.for_endpoint(local=True)

        assert (budget.passages, budget.passage_chars, budget.history_turns) == (
            3,
            800,
            1,
        )
        assert (budget.input_tokens, budget.max_tokens) == (1600, 300)
        assert budget.temperature == 0.2 and not budget.general_anki and budget.local

    def test_cloud_is_larger_and_may_add_general_anki(self):
        budget = ContextBudget.for_endpoint(local=False)

        assert (budget.passages, budget.passage_chars, budget.history_turns) == (
            6,
            1200,
            2,
        )
        assert (budget.input_tokens, budget.max_tokens) == (5000, 700)
        assert budget.general_anki and not budget.local


class TestLocal:
    @pytest.mark.parametrize(
        "config",
        [
            {"runtime": "omnia_infer", "base_url": "http://10.0.0.5:8000/v1"},
            {"base_url": "http://127.0.0.1:8000/v1"},
            {"base_url": "http://localhost:11434/v1"},
            {"base_url": "http://[::1]:8000/v1"},
        ],
    )
    def test_a_runtime_or_a_loopback_address_is_local(self, config):
        assert ContextBudget.is_local(config)

    def test_a_remote_address_is_not(self):
        assert not ContextBudget.is_local({"base_url": "https://api.openai.com/v1"})
        assert not ContextBudget.is_local({})


class TestTokens:
    def test_vietnamese_counts_more_tokens_per_character(self):
        text = "x" * 350

        assert ContextBudget.tokens(text, "vi") > ContextBudget.tokens(text, "en")
