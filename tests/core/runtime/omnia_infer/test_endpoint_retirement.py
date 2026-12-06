"""The endpoint an older build registered: removed once when nothing names it (ADR-068)."""

from __future__ import annotations

import pytest

from omnia.core.config.repository import ConfigRepository
from omnia.core.config.storage.loader import TomlConfigLoader
from omnia.core.providers.presets import AIChoice
from omnia.core.runtime.omnia_infer import (
    OmniaInferSettings,
    RegisteredEndpointRetirement,
    RuntimeKey,
)

_OLD = "custom:omnia-infer (local)"
_TOKEN = "t" * 43


@pytest.fixture
def repo(tmp_path) -> ConfigRepository:
    repo = ConfigRepository(TomlConfigLoader(tmp_path))
    repo.update_section("omnia_infer", {"port": 8771, "desired": "running"})
    repo.add_custom_provider("llm", "omnia-infer (local)")
    repo.set_provider_fields(
        "llm",
        _OLD,
        [
            ("base_url", "text", "http://127.0.0.1:8771/v1"),
            ("api_key", "secret", _TOKEN),
            ("runtime", "text", "omnia_infer"),
        ],
    )
    return repo


def _retire(repo, stored=()) -> str:
    return RegisteredEndpointRetirement(repo, lambda: list(stored)).run()


class TestNamedNowhere:
    def test_it_is_removed_and_its_key_kept_for_the_runtime(self, repo):
        mine = repo.add_custom_provider("llm", "mine")

        assert _retire(repo) == "removed"

        assert repo.llm_settings().custom_providers() == [mine]
        assert RuntimeKey(repo).read() == _TOKEN
        assert OmniaInferSettings(repo).registered_endpoint() == "removed"

    def test_a_learners_endpoint_named_like_it_is_never_touched(self, tmp_path):
        repo = ConfigRepository(TomlConfigLoader(tmp_path))
        repo.add_custom_provider("llm", "omnia-infer (local)")

        assert _retire(repo) == ""
        assert repo.llm_settings().custom_providers() == [_OLD]


class TestAModelChosenOnIt:
    """In use with no setting naming it: the Assistant, left on Omnia's default, answers
    through the runtime's endpoint and the model chosen on its card (review of #265)."""

    @pytest.mark.parametrize("field", ["text_model", "image_model", "stt_model"])
    def test_a_model_chosen_on_it_keeps_it(self, repo, field):
        repo.set_provider_fields(
            "llm", _OLD, [(field, "text", "qwen2.5-1.5b-instruct")]
        )

        assert _retire(repo) == "kept"
        assert _OLD in repo.llm_settings().custom_providers()

    def test_the_assistant_still_answers_through_it_afterwards(self, repo):
        from types import SimpleNamespace

        from omnia.core.assistant import READY, AssistantModelChooser
        from omnia.core.runtime.omnia_infer import SetupState

        repo.set_provider_fields(
            "llm", _OLD, [("text_model", "text", "qwen2.5-1.5b-instruct")]
        )
        runtime = SimpleNamespace(
            status=lambda: SimpleNamespace(state=SetupState.RUNNING, desired="running")
        )
        before = AssistantModelChooser(repo, runtime).pick()

        _retire(repo)

        after = AssistantModelChooser(repo, runtime).pick()
        assert before == after
        assert (after.provider, after.state, after.model) == (
            _OLD,
            READY,
            "qwen2.5-1.5b-instruct",
        )


class TestNamedSomewhere:
    def test_omnias_default_naming_it_keeps_it(self, repo):
        repo.set_active_llm(_OLD)

        assert _retire(repo) == "kept"

        assert _OLD in repo.llm_settings().custom_providers()
        assert RuntimeKey(repo).read() == _TOKEN

    def test_a_feature_preset_naming_it_keeps_it(self, repo):
        repo.set_ai_choice("assistant", "text", AIChoice(_OLD, "qwen3"))

        assert _retire(repo) == "kept"

    def test_a_smart_notes_field_in_the_collection_keeps_it(self, repo):
        smart_notes = {
            "omnia:smart_notes": {
                "note_types": {"Vocab": {"fields": [{"provider": _OLD.upper()}]}}
            }
        }

        assert _retire(repo, [smart_notes]) == "kept"

    def test_a_label_it_had_before_keeps_it(self, repo):
        # omnia-llm 0.3's "omnia-llm (local)", renamed by 0.4: a synced pin may still use it.
        now = repo.rename_custom_provider("llm", _OLD, "omnia-infer (local) renamed")

        assert _retire(repo, [{"pin": _OLD}]) == "kept"
        assert now in repo.llm_settings().custom_providers()

    def test_a_kept_one_is_never_asked_about_again(self, repo):
        repo.set_active_llm(_OLD)
        _retire(repo)
        repo.set_active_llm("openai")

        assert _retire(repo) == ""
        assert _OLD in repo.llm_settings().custom_providers()


class TestCannotTell:
    def test_with_the_collection_unreadable_nothing_is_done(self, repo):
        outcome = RegisteredEndpointRetirement(repo, lambda: None).run()

        assert outcome == ""
        assert _OLD in repo.llm_settings().custom_providers()
        assert OmniaInferSettings(repo).registered_endpoint() == ""


class TestOmniaLlm:
    def test_an_endpoint_0_3_registered_is_settled_the_same_way(self, tmp_path):
        repo = ConfigRepository(TomlConfigLoader(tmp_path))
        repo.add_custom_provider("llm", "omnia-llm (local)")
        repo.set_provider_fields(
            "llm",
            "custom:omnia-llm (local)",
            [("api_key", "secret", _TOKEN), ("runtime", "text", "omnia_llm")],
        )

        assert _retire(repo) == "removed"
        assert repo.llm_settings().custom == {}
        assert RuntimeKey(repo).read() == _TOKEN
