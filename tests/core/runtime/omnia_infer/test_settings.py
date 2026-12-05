"""omnia-infer's per-machine settings, ``machine.toml [omnia_infer]``, on a real repository."""

from __future__ import annotations

import pytest

from omnia.core.config.repository import ConfigRepository
from omnia.core.config.storage.loader import CollectionConfigLoader, TomlConfigLoader
from omnia.core.runtime.omnia_infer.settings import (
    OmniaInferChoice,
    OmniaInferSettings,
)


class _FakeCol:
    def __init__(self) -> None:
        self.conf: dict[str, object] = {}

    def get_config(self, key, default=None):
        return self.conf.get(key, default)

    def set_config(self, key, value):
        self.conf[key] = value


@pytest.fixture(params=["toml", "collection"])
def repo(request, tmp_path) -> ConfigRepository:
    """A real repository on each backend: the section must reach machine.toml on both."""
    if request.param == "toml":
        return ConfigRepository(TomlConfigLoader(tmp_path))
    return ConfigRepository(
        CollectionConfigLoader(tmp_path, col_provider=lambda: _FakeCol())
    )


class TestWhereItIsKept:
    def test_the_section_is_per_machine(self):
        assert ConfigRepository._file_for("omnia_infer") == "machine.toml"

    def test_a_write_lands_in_machine_toml_and_reads_back(self, repo, tmp_path):
        settings = OmniaInferSettings(repo)

        settings.remember(port=8771)
        settings.set_desired("running")

        assert settings.read() == OmniaInferChoice(port=8771, desired="running")
        assert "omnia_infer" in (tmp_path / "machine.toml").read_text(encoding="utf-8")


class TestReading:
    def test_nothing_stored_reads_as_not_set_up(self, repo):
        assert OmniaInferSettings(repo).read() == OmniaInferChoice()

    @pytest.mark.parametrize(
        ("raw", "expected"),
        [
            ({"port": "nope"}, OmniaInferChoice()),
            ({"port": 70000}, OmniaInferChoice()),
            ({"port": True}, OmniaInferChoice()),
            ({"mode": "tpu"}, OmniaInferChoice()),
            ({"desired": "sleeping"}, OmniaInferChoice()),
        ],
    )
    def test_a_hand_edited_value_reads_as_its_default(self, repo, raw, expected):
        repo.update_section("omnia_infer", raw)

        assert OmniaInferSettings(repo).read() == expected

    def test_a_key_a_newer_build_added_survives_a_write(self, repo):
        repo.update_section("omnia_infer", {"future": "kept"})

        OmniaInferSettings(repo).set_desired("stopped")

        assert repo.raw_section("omnia_infer")["future"] == "kept"


class TestWriting:
    def test_only_the_given_values_change(self, repo):
        settings = OmniaInferSettings(repo)
        settings.remember(port=9000)

        settings.set_desired("running")

        assert settings.read() == OmniaInferChoice(port=9000, desired="running")

    def test_an_unknown_desired_value_is_refused(self, repo):
        with pytest.raises(ValueError, match="desired"):
            OmniaInferSettings(repo).set_desired("paused")


class TestTheOmniaLlmSection:
    """``[omnia_llm]``, omnia-llm 0.3's name for the section (ADR-010)."""

    def test_it_is_per_machine_too(self):
        assert ConfigRepository._file_for("omnia_llm") == "machine.toml"

    def test_it_is_read_while_the_new_section_is_absent(self, repo):
        repo.update_section(
            "omnia_llm",
            {"port": 50331, "mode": "gpu", "model": "qwen3-4b", "desired": "stopped"},
        )

        assert OmniaInferSettings(repo).read() == OmniaInferChoice(
            port=50331, mode="gpu", model="qwen3-4b", desired="stopped"
        )

    def test_the_first_write_copies_it_and_never_touches_it(self, repo):
        old = {"port": 50331, "mode": "cpu", "model": "q", "desired": "running"}
        repo.update_section("omnia_llm", old)
        settings = OmniaInferSettings(repo)

        settings.set_desired("stopped")

        assert settings.read() == OmniaInferChoice(
            port=50331, mode="cpu", model="q", desired="stopped"
        )
        assert repo.raw_section("omnia_llm") == old
        assert repo.raw_section("omnia_infer")["port"] == 50331

    def test_running_it_twice_changes_nothing_more(self, repo):
        repo.update_section("omnia_llm", {"port": 50331, "desired": "running"})
        settings = OmniaInferSettings(repo)
        settings.remember(port=50331)
        first = repo.raw_section("omnia_infer")

        settings.remember(port=50331)

        assert repo.raw_section("omnia_infer") == first

    def test_the_new_section_wins_once_it_exists(self, repo):
        repo.update_section("omnia_llm", {"port": 1111, "desired": "running"})
        repo.update_section("omnia_infer", {"port": 2222, "desired": "stopped"})

        assert OmniaInferSettings(repo).read() == OmniaInferChoice(
            port=2222, desired="stopped"
        )

    def test_its_desired_is_readable_on_its_own(self, repo):
        repo.update_section("omnia_llm", {"desired": "running"})
        repo.update_section("omnia_infer", {"desired": "stopped"})

        assert OmniaInferSettings(repo).legacy_desired() == "running"
