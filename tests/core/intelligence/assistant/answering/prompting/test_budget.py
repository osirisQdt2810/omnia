"""One budget for every model (ADR-058); what counts as a local endpoint (for the pane)."""

from __future__ import annotations

import pytest

from omnia.core.intelligence.assistant.answering.prompting import ContextBudget
from omnia.core.intelligence.providers.llm import ContextWindow


class TestTheBudget:
    def test_one_budget_for_every_model(self):
        budget = ContextBudget()

        assert (budget.passages, budget.passage_chars, budget.history_turns) == (
            7,
            1500,
            2,
        )
        assert (budget.input_tokens, budget.max_tokens) == (6000, 500)
        assert budget.collection_chars == 2000 and budget.temperature == 0.2

    def test_prompt_and_answer_fit_omnia_infer_s_context_with_room_to_spare(self):
        budget = ContextBudget()

        assert budget.context_tokens == 8192
        assert budget.input_tokens + budget.max_tokens <= 0.85 * budget.context_tokens

    def test_it_says_nothing_about_where_the_model_runs(self):
        fields = set(ContextBudget.__dataclass_fields__)

        assert not fields & {"local", "general_anki"}


class TestFittedToTheWindow:
    def test_an_unknown_or_assumed_window_keeps_the_budget(self):
        budget = ContextBudget()

        assert budget.within(ContextWindow()) is budget
        assert budget.within(ContextWindow(8192)) is budget

    @pytest.mark.parametrize("budget", [ContextBudget(), ContextBudget.agent()])
    def test_a_4096_window_shrinks_the_input_so_the_answer_still_fits(self, budget):
        fitted = budget.within(ContextWindow(4096))

        assert fitted.input_tokens < budget.input_tokens
        assert fitted.input_tokens + fitted.reserve_tokens + 500 <= 4096
        assert fitted.passages == budget.passages

    def test_a_larger_window_grows_the_input_at_most_twice(self):
        budget = ContextBudget.agent()

        assert budget.within(ContextWindow(16384)).input_tokens == 6400
        assert budget.within(ContextWindow(1_048_576)).input_tokens == 6400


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
        english = "Auto Flip shows the answer after a delay. " * 10
        vietnamese = "Auto Flip hiện đáp án sau một khoảng chờ. " * 10

        assert len(english) == len(vietnamese)
        assert ContextBudget.tokens(vietnamese) > ContextBudget.tokens(english)

    def test_each_line_is_counted_in_its_own_language(self):
        # A prompt to a Vietnamese learner is mostly English: the rules, the facts, English
        # guides. Counting every line at the Vietnamese rate read 2,650 tokens as 4,000 and
        # cost the answer three of its four passages.
        english = "Overdue Guard lowers a late card's grade.\n" * 40
        question = "Bật Typing Accuracy thì chuyện gì xảy ra?\n"

        mixed = ContextBudget.tokens(english + question)

        assert mixed < 1.1 * ContextBudget.tokens(english) + ContextBudget.tokens(
            question
        )
        assert mixed < len(english + question) / 3.0
