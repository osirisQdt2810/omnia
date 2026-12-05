"""Registering omnia-infer as an endpoint, on a real repository in a temporary folder."""

from __future__ import annotations

import pytest

from omnia.core.config.repository import ConfigRepository
from omnia.core.config.storage.loader import TomlConfigLoader
from omnia.core.runtime.omnia_infer.endpoint_link import OmniaInferEndpointLink

_URL = "http://127.0.0.1:8771/v1"
_TOKEN = "t" * 43


@pytest.fixture
def repo(tmp_path) -> ConfigRepository:
    return ConfigRepository(TomlConfigLoader(tmp_path))


class TestRegistering:
    def test_creates_the_endpoint_with_url_model_runtime_and_a_secret_key(
        self, repo, tmp_path
    ):
        provider = OmniaInferEndpointLink(repo).link(
            base_url=_URL, token=_TOKEN, model="qwen3-1.7b-q4_k_m"
        )

        assert provider == "custom:omnia-infer (local)"
        assert repo.llm_settings().subsection(provider).former_labels == []
        settings = repo.llm_settings().subsection(provider)
        assert settings.base_url == _URL
        assert settings.text_model == "qwen3-1.7b-q4_k_m"
        assert settings.runtime == "omnia_infer"
        assert settings.api_key == _TOKEN  # resolved from the secrets store
        stored = (tmp_path / "providers.toml").read_text(encoding="utf-8")
        assert _TOKEN not in stored
        assert "secret:" in stored

    def test_running_it_again_updates_the_same_endpoint(self, repo):
        link = OmniaInferEndpointLink(repo)
        link.link(base_url=_URL, token=_TOKEN, model="a")

        link.link(base_url="http://127.0.0.1:9000/v1", token=_TOKEN, model="b")

        assert list(repo.llm_settings().custom) == ["omnia-infer (local)"]
        settings = repo.llm_settings().subsection(link.find())
        assert (settings.base_url, settings.text_model) == (
            "http://127.0.0.1:9000/v1",
            "b",
        )

    def test_a_learners_endpoint_of_the_same_name_is_left_alone(self, repo):
        repo.add_custom_provider("llm", "omnia-infer (local)")
        repo.set_provider_fields(
            "llm",
            "custom:omnia-infer (local)",
            [("base_url", "text", "http://mine/v1")],
        )

        provider = OmniaInferEndpointLink(repo).link(
            base_url=_URL, token=_TOKEN, model="m"
        )

        assert provider == "custom:omnia-infer (local) 2"
        mine = repo.llm_settings().subsection("custom:omnia-infer (local)")
        assert mine.base_url == "http://mine/v1"
        assert mine.runtime == ""

    def test_a_renamed_managed_endpoint_is_still_found(self, repo):
        repo.add_custom_provider("llm", "my local model")
        repo.set_provider_fields(
            "llm", "custom:my local model", [("runtime", "text", "omnia_infer")]
        )

        assert (
            OmniaInferEndpointLink(repo).link(base_url=_URL, token=_TOKEN, model="m")
            == "custom:my local model"
        )

    def test_the_default_provider_and_presets_are_untouched(self, repo):
        before = (repo.llm_settings().provider, repo.raw_section("ai_presets"))

        OmniaInferEndpointLink(repo).link(base_url=_URL, token=_TOKEN, model="m")

        assert (repo.llm_settings().provider, repo.raw_section("ai_presets")) == before

    def test_nothing_is_written_when_nothing_changed(self, repo, tmp_path):
        link = OmniaInferEndpointLink(repo)
        link.link(base_url=_URL, token=_TOKEN, model="m")
        stamp = (tmp_path / "providers.toml").stat().st_mtime_ns

        link.link(base_url=_URL, token=_TOKEN, model="m")

        assert (tmp_path / "providers.toml").stat().st_mtime_ns == stamp


class TestModels:
    def test_a_new_endpoint_has_no_model_chosen(self, repo):
        link = OmniaInferEndpointLink(repo)

        link.link(base_url=_URL, token=_TOKEN)

        assert link.models() == ("", "")

    def test_none_keeps_the_stored_models_and_a_value_replaces_one(self, repo):
        link = OmniaInferEndpointLink(repo)
        link.link(base_url=_URL, token=_TOKEN, model="q", stt_model="whisper-small.en")

        link.link(base_url="http://127.0.0.1:9/v1", token=_TOKEN)
        assert link.models() == ("q", "whisper-small.en")

        link.link(base_url=_URL, token=_TOKEN, stt_model="")
        assert link.models() == ("q", "")


class TestTheOmniaLlmEndpoint:
    """An endpoint omnia-llm 0.3 registered: relabelled, its old id still resolving."""

    @pytest.fixture
    def legacy(self, repo):
        repo.add_custom_provider("llm", "omnia-llm (local)")
        repo.set_provider_fields(
            "llm",
            "custom:omnia-llm (local)",
            [
                ("base_url", "text", _URL),
                ("api_key", "secret", _TOKEN),
                ("text_model", "text", "qwen3-1.7b-q4_k_m"),
                ("runtime", "text", "omnia_llm"),
            ],
        )
        return repo

    def test_it_is_found_by_its_old_runtime(self, legacy):
        assert OmniaInferEndpointLink(legacy).find() == "custom:omnia-llm (local)"

    def test_migrate_relabels_it_rewrites_runtime_and_keeps_the_key(
        self, legacy, tmp_path
    ):
        provider = OmniaInferEndpointLink(legacy).migrate()

        assert provider == "custom:omnia-infer (local)"
        assert list(legacy.llm_settings().custom) == ["omnia-infer (local)"]
        settings = legacy.llm_settings().subsection(provider)
        assert settings.runtime == "omnia_infer"
        assert settings.api_key == _TOKEN
        assert settings.text_model == "qwen3-1.7b-q4_k_m"
        assert settings.former_labels == ["omnia-llm (local)"]
        secrets = tmp_path / ".secrets"
        assert list(secrets.glob("*omnia-infer*"))
        assert not list(secrets.glob("*omnia-llm*"))

    def test_the_old_id_still_resolves_to_it(self, legacy):
        OmniaInferEndpointLink(legacy).migrate()

        llm = legacy.llm_settings()
        assert llm.canonical_provider("custom:omnia-llm (local)") == (
            "custom:omnia-infer (local)"
        )
        assert llm.subsection("custom:omnia-llm (local)").api_key == _TOKEN

    def test_the_default_provider_naming_it_follows(self, legacy):
        legacy.set_active_llm("custom:omnia-llm (local)")

        OmniaInferEndpointLink(legacy).migrate()

        assert legacy.llm_settings().provider == "custom:omnia-infer (local)"

    def test_migrate_twice_changes_nothing_more(self, legacy, tmp_path):
        link = OmniaInferEndpointLink(legacy)
        link.migrate()
        stamp = (tmp_path / "providers.toml").stat().st_mtime_ns

        assert link.migrate() == "custom:omnia-infer (local)"
        assert (tmp_path / "providers.toml").stat().st_mtime_ns == stamp

    def test_a_label_the_learner_chose_is_kept(self, repo):
        repo.add_custom_provider("llm", "my mac")
        repo.set_provider_fields(
            "llm", "custom:my mac", [("runtime", "text", "omnia_llm")]
        )

        assert OmniaInferEndpointLink(repo).migrate() == "custom:my mac"
        assert repo.llm_settings().subsection("custom:my mac").runtime == "omnia_infer"

    @pytest.mark.parametrize(
        ("label", "renamed"),
        [
            ("omnia-llm (local) 2", True),
            ("omnia-llm (local) GPU box", False),
        ],
    )
    def test_only_the_labels_0_3_gave_are_renamed(self, repo, label, renamed):
        repo.add_custom_provider("llm", label)
        repo.set_provider_fields(
            "llm", f"custom:{label}", [("runtime", "text", "omnia_llm")]
        )

        provider = OmniaInferEndpointLink(repo).migrate()

        assert (provider == "custom:omnia-infer (local)") is renamed
        assert (provider == f"custom:{label}") is not renamed

    def test_a_learners_omnia_infer_endpoint_is_not_taken(self, legacy):
        legacy.add_custom_provider("llm", "omnia-infer (local)")

        provider = OmniaInferEndpointLink(legacy).migrate()

        assert provider == "custom:omnia-infer (local) 2"
        mine = legacy.llm_settings().subsection("custom:omnia-infer (local)")
        assert mine.runtime == ""

    def test_link_brings_it_up_to_date_on_the_way(self, legacy):
        provider = OmniaInferEndpointLink(legacy).link(base_url=_URL, token=_TOKEN)

        assert provider == "custom:omnia-infer (local)"
        assert len(legacy.llm_settings().custom) == 1


class TestReading:
    def test_no_managed_endpoint_has_no_token(self, repo):
        link = OmniaInferEndpointLink(repo)

        assert (link.find(), link.token()) == ("", "")

    def test_the_token_is_the_endpoints_key(self, repo):
        link = OmniaInferEndpointLink(repo)
        link.link(base_url=_URL, token=_TOKEN, model="m")

        assert link.token() == _TOKEN
