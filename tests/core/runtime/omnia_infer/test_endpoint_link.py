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


class TestReading:
    def test_no_managed_endpoint_has_no_token(self, repo):
        link = OmniaInferEndpointLink(repo)

        assert (link.find(), link.token()) == ("", "")

    def test_the_token_is_the_endpoints_key(self, repo):
        link = OmniaInferEndpointLink(repo)
        link.link(base_url=_URL, token=_TOKEN, model="m")

        assert link.token() == _TOKEN
