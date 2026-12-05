"""One budget for every model (ADR-058); what counts as a local endpoint (for the pane)."""

from __future__ import annotations

import pytest

from omnia.core.assistant.prompting import ContextBudget


class TestTheBudget:
    def test_one_budget_for_every_model(self):
        budget = ContextBudget()

        assert (budget.passages, budget.passage_chars, budget.history_turns) == (
            4,
            1000,
            2,
        )
        assert (budget.input_tokens, budget.max_tokens) == (3600, 500)
        assert budget.collection_chars == 2000 and budget.temperature == 0.2

    def test_it_says_nothing_about_where_the_model_runs(self):
        fields = set(ContextBudget.__dataclass_fields__)

        assert not fields & {"local", "general_anki"}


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
