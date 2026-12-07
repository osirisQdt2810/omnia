"""omnia-infer's key in the secrets store, on a real repository in a temporary folder."""

from __future__ import annotations

import pytest

from omnia.core.components.config.repository import ConfigRepository
from omnia.core.components.config.storage.loader import TomlConfigLoader
from omnia.core.system.native_runtimes.omnia_infer import RuntimeKey

_TOKEN = "t" * 43


@pytest.fixture
def repo(tmp_path) -> ConfigRepository:
    return ConfigRepository(TomlConfigLoader(tmp_path))


class TestTheKey:
    def test_a_fresh_machine_has_none(self, repo):
        assert RuntimeKey(repo).read() == ""

    def test_a_kept_key_is_read_back_and_only_the_secrets_store_holds_it(
        self, repo, tmp_path
    ):
        RuntimeKey(repo).keep(_TOKEN)

        assert RuntimeKey(repo).read() == _TOKEN
        assert (tmp_path / ".secrets" / "runtime.omnia_infer.api_key").exists()
        written = "".join(p.read_text() for p in tmp_path.glob("*.toml"))
        assert _TOKEN not in written

    def test_keeping_the_same_key_writes_nothing(self, repo, tmp_path):
        key = RuntimeKey(repo)
        key.keep(_TOKEN)
        stored = tmp_path / ".secrets" / "runtime.omnia_infer.api_key"
        stamp = stored.stat().st_mtime_ns

        key.keep(_TOKEN)

        assert stored.stat().st_mtime_ns == stamp

    def test_an_endpoint_an_older_build_registered_lends_its_key(self, repo):
        # Before ADR-068 the key lived only on that endpoint.
        repo.add_custom_provider("llm", "omnia-infer (local)")
        repo.set_provider_fields(
            "llm",
            "custom:omnia-infer (local)",
            [("api_key", "secret", _TOKEN), ("runtime", "text", "omnia_infer")],
        )

        assert RuntimeKey(repo).read() == _TOKEN

    def test_a_learners_endpoint_lends_nothing(self, repo):
        repo.add_custom_provider("llm", "mine")
        repo.set_provider_fields("llm", "custom:mine", [("api_key", "secret", "k")])

        assert RuntimeKey(repo).read() == ""


class TestKeepingTheRegisteredKey:
    def _registered(self, repo) -> None:
        repo.add_custom_provider("llm", "omnia-infer (local)")
        repo.set_provider_fields(
            "llm",
            "custom:omnia-infer (local)",
            [("api_key", "secret", "old"), ("runtime", "text", "omnia_infer")],
        )

    def test_it_becomes_the_runtimes_key_when_there_is_none(self, repo):
        self._registered(repo)

        RuntimeKey(repo).keep_registered()
        repo.remove_custom_provider("llm", "custom:omnia-infer (local)")

        assert RuntimeKey(repo).read() == "old"

    def test_a_key_made_since_is_never_replaced_by_it(self, repo):
        self._registered(repo)
        RuntimeKey(repo).keep("newer")

        RuntimeKey(repo).keep_registered()

        assert RuntimeKey(repo).read() == "newer"
