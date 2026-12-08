"""The agent's limits fitted to the model's window (``agent/policy.py``): the answer budget
``min(window - prompt - reserve, max output, ceiling)`` with a floor, and the sizes of a run.
"""

from __future__ import annotations

import pytest

from omnia.core.intelligence.assistant.agent import AgentPolicy
from omnia.core.intelligence.providers.llm import ContextWindow


class TestTheAnswerBudget:
    @pytest.mark.parametrize("prompt", [1000, 3200, 6000, 7600])
    def test_an_unknown_window_is_budgeted_as_before(self, prompt):
        policy = AgentPolicy()
        before = max(500, min(3000, 8192 - prompt - 1000))  # ADR-081

        assert policy.answer_tokens(prompt) == before
        assert policy.answer_tokens(prompt, ContextWindow()) == before

    @pytest.mark.parametrize("prompt", [4200, 6000, 7600])
    def test_a_known_8192_window_matches_once_the_prompt_fills_it(self, prompt):
        policy = AgentPolicy()

        known = policy.answer_tokens(prompt, ContextWindow(8192))

        assert known == policy.answer_tokens(prompt)

    def test_a_known_8192_window_lifts_the_3000_cap_within_the_window(self):
        assert (
            AgentPolicy().answer_tokens(3200, ContextWindow(8192)) == 8192 - 3200 - 1000
        )

    def test_a_16k_window_writes_more(self):
        policy = AgentPolicy()

        bigger = policy.answer_tokens(9000, ContextWindow(16384))

        assert bigger == 16384 - 9000 - 1000
        assert bigger > policy.answer_tokens(9000, ContextWindow(8192)) == 500

    def test_a_huge_window_is_held_by_the_soft_ceiling(self):
        assert AgentPolicy().answer_tokens(3000, ContextWindow(1_048_576)) == 8192

    def test_and_by_the_models_own_output_limit(self):
        window = ContextWindow(128_000, 4_096)

        assert AgentPolicy().answer_tokens(3000, window) == 4_096

    def test_a_full_window_still_gets_the_floor(self):
        assert AgentPolicy().answer_tokens(3800, ContextWindow(4096)) == 500

    def test_the_output_limit_wins_even_over_the_floor(self):
        assert AgentPolicy().answer_tokens(100, ContextWindow(8192, 300)) == 300


class TestFittingTheRun:
    def test_an_unknown_window_keeps_the_policy(self):
        policy = AgentPolicy()

        assert policy.within(None) is policy
        assert policy.within(ContextWindow()) is policy
        assert policy.within(ContextWindow(8192)) is policy

    def test_a_4096_window_shrinks_the_conversation_and_the_results(self):
        fitted = AgentPolicy().within(ContextWindow(4096))
        scale = 3096 / 7192

        assert fitted.input_tokens == int(6000 * scale)
        assert fitted.observation_chars == int(4600 * scale)
        assert fitted.round_chars == int(4800 * scale)

    def test_a_4096_window_leaves_the_floor_whenever_tools_are_offered(self):
        window = ContextWindow(4096)
        fitted = AgentPolicy().within(window)

        # The largest conversation still offered tools: its answer keeps the floor inside
        # the window, the reserve (tool schemas) included.
        largest = fitted.input_tokens
        assert fitted.answer_tokens(largest, window) >= 500
        assert largest + fitted.reserve_tokens + 500 <= window.context_tokens

    def test_a_larger_window_grows_the_conversation_not_the_results(self):
        fitted = AgentPolicy().within(ContextWindow(1_048_576))

        assert fitted.input_tokens == 12000
        assert (fitted.observation_chars, fitted.round_chars) == (4600, 4800)

    def test_fitting_twice_to_one_window_changes_nothing(self):
        window = ContextWindow(32_768)
        fitted = AgentPolicy().within(window)

        assert fitted.within(window) is fitted


class TestEarlierTurns:
    def test_on_the_assumed_window_there_is_no_room_beyond_the_rounds(self):
        policy = AgentPolicy()

        assert policy.history_room() == 0
        assert policy.with_history(2500) is policy

    def test_a_large_window_holds_them_beyond_the_conversation_s_size(self):
        window = ContextWindow(32_768)
        fitted = AgentPolicy().within(window)

        grown = fitted.with_history(5000, window)

        assert fitted.history_room(window) > 5000
        assert grown.input_tokens == fitted.input_tokens + 5000
        # The largest conversation still offered tools, plus a round, leaves the floor.
        assert grown.answer_tokens(grown.input_tokens + 1400, window) >= 500

    def test_they_grow_it_only_as_far_as_the_window_lets_them(self):
        window = ContextWindow(16_384)
        fitted = AgentPolicy().within(window)

        grown = fitted.with_history(50_000, window)

        assert grown.input_tokens == fitted.input_tokens + fitted.history_room(window)
        assert grown.input_tokens + 500 + 1000 + 1371 <= 16_384
