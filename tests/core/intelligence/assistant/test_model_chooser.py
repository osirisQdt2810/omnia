"""Which model answers: the stored choice, the running local runtime, the default, or none.

On a real repository in a temporary folder; the runtime is a fake that only reports a status.
"""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from omnia.core.components.config.repository import ConfigRepository
from omnia.core.components.config.storage.loader import TomlConfigLoader
from omnia.core.intelligence.assistant import (
    NEEDS_SETUP,
    READY,
    STOPPED,
    AssistantModelChooser,
)
from omnia.core.intelligence.providers.presets import AIChoice
from omnia.core.system.native_runtimes.omnia_infer import SetupState


@pytest.fixture
def repo(tmp_path) -> ConfigRepository:
    return ConfigRepository(TomlConfigLoader(tmp_path))


class _Runtime:
    def __init__(self, state=SetupState.RUNNING, desired="running"):
        self.state, self.desired = state, desired
        self.asked = 0

    def status(self):
        self.asked += 1
        return SimpleNamespace(state=self.state, desired=self.desired)


def _managed(repo, *, desired="running", model="qwen3") -> str:
    """The endpoint the learner added at the installed runtime's address (ADR-068)."""
    provider = repo.add_custom_provider("llm", "omnia-infer (local)")
    repo.set_provider_fields(
        "llm",
        provider,
        [
            ("base_url", "text", "http://127.0.0.1:8771/v1"),
            ("api_key", "secret", "t" * 43),
            ("text_model", "text", model),
        ],
    )
    repo.update_section("omnia_infer", {"desired": desired, "port": 8771})
    return provider


def _with_default_key(repo) -> None:
    repo.set_active_llm("openai")
    repo.set_provider_fields("llm", "openai", [("api_key", "secret", "sk-test-key")])


class TestOrder:
    def test_a_stored_choice_wins(self, repo):
        _managed(repo)
        repo.set_ai_choice("assistant", "text", AIChoice("openai", "gpt-4o-mini"))

        pick = AssistantModelChooser(repo, _Runtime()).pick()

        assert (pick.provider, pick.state, pick.local) == ("", READY, False)
        assert (pick.label, pick.model) == ("openai", "gpt-4o-mini")

    def test_next_the_running_managed_endpoint_even_before_it_started(self, repo):
        provider = _managed(repo)
        _with_default_key(repo)

        pick = AssistantModelChooser(repo, _Runtime(state=SetupState.IDLE)).pick()

        assert (pick.provider, pick.state, pick.local) == (provider, READY, True)
        assert pick.label == "omnia-infer (local)" and pick.model == "qwen3"

    def test_a_managed_endpoint_with_no_model_chosen_is_skipped(self, repo):
        # Installed with no model (omnia-infer 0.4): nothing is picked for the learner.
        _managed(repo, model="")
        _with_default_key(repo)

        pick = AssistantModelChooser(repo, _Runtime()).pick()

        assert (pick.provider, pick.label) == ("", "openai")

    def test_a_managed_endpoint_with_no_model_and_no_default_needs_setup(self, repo):
        _managed(repo, model="")

        assert AssistantModelChooser(repo, _Runtime()).pick().state == NEEDS_SETUP

    def test_a_runtime_the_learner_stopped_is_stopped(self, repo):
        _managed(repo, desired="stopped")
        _with_default_key(repo)

        pick = AssistantModelChooser(
            repo, _Runtime(state=SetupState.STOPPED, desired="stopped")
        ).pick()

        assert pick.state == STOPPED

    def test_next_omnias_default_when_it_can_answer(self, repo):
        _with_default_key(repo)

        pick = AssistantModelChooser(
            repo, _Runtime(state=SetupState.NOT_INSTALLED, desired="")
        ).pick()

        assert (pick.provider, pick.state, pick.local) == ("", READY, False)
        assert pick.label == "openai"

    def test_otherwise_it_needs_setup(self, repo):
        pick = AssistantModelChooser(
            repo, _Runtime(state=SetupState.NOT_INSTALLED, desired="")
        ).pick()

        assert pick.state == NEEDS_SETUP

    def test_a_stored_blank_choice_is_omnias_default_on_purpose(self, repo):
        _managed(repo)
        repo.set_ai_choice("assistant", "text", AIChoice())

        pick = AssistantModelChooser(repo, _Runtime()).pick()

        assert (
            pick.state == NEEDS_SETUP
        )  # the default has no key here; local is skipped

    def test_a_synced_choice_naming_a_missing_endpoint_needs_setup(self, repo):
        repo.set_ai_choice("assistant", "text", AIChoice("custom:elsewhere", "m"))

        assert AssistantModelChooser(repo, None).pick().state == NEEDS_SETUP

    def test_a_self_hosted_default_needs_only_its_address(self, repo):
        provider = repo.add_custom_provider("llm", "home")
        repo.set_provider_fields(
            "llm", provider, [("base_url", "text", "http://localhost:11434/v1")]
        )
        repo.set_active_llm(provider)

        pick = AssistantModelChooser(repo, None).pick()

        assert pick.state == READY and pick.local

    def test_a_failing_runtime_is_skipped(self, repo):
        class _Broken:
            def status(self):
                raise RuntimeError("boom")

        _with_default_key(repo)

        assert AssistantModelChooser(repo, _Broken()).pick().label == "openai"


class TestTheRuntimeIsFoundByItsAddress:
    """No endpoint is registered for the runtime (ADR-068): the one at its address is it."""

    def test_an_endpoint_on_another_port_is_not_the_runtime(self, repo):
        provider = _managed(repo)
        repo.set_provider_fields(
            "llm", provider, [("base_url", "text", "http://127.0.0.1:9999/v1")]
        )
        _with_default_key(repo)

        assert AssistantModelChooser(repo, _Runtime()).pick().label == "openai"

    def test_a_chosen_endpoint_at_its_address_is_stopped_with_it(self, repo):
        provider = _managed(repo, desired="stopped")
        repo.set_ai_choice("assistant", "text", AIChoice(provider, "qwen3"))

        pick = AssistantModelChooser(repo, _Runtime()).pick()

        assert pick.state == STOPPED and pick.local

    def test_the_first_endpoint_with_a_text_model_answers(self, repo):
        _managed(repo, model="")
        second = repo.add_custom_provider("llm", "mine")
        repo.set_provider_fields(
            "llm",
            second,
            [
                ("base_url", "text", "http://localhost:8771/v1"),
                ("text_model", "text", "gemma"),
            ],
        )

        pick = AssistantModelChooser(repo, _Runtime()).pick()

        assert (pick.provider, pick.model) == (second, "gemma")
