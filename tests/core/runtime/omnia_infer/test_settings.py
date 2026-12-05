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

        settings.remember(port=8771, mode="gpu", model="m")
        settings.set_desired("running")

        assert settings.read() == OmniaInferChoice(
            port=8771, mode="gpu", model="m", desired="running"
        )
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
        settings.remember(port=9000, mode="cpu", model="a")

        settings.remember(model="b")

        assert settings.read().port == 9000
        assert settings.read().model == "b"

    def test_an_unknown_desired_value_is_refused(self, repo):
        with pytest.raises(ValueError, match="desired"):
            OmniaInferSettings(repo).set_desired("paused")

    def test_an_unknown_mode_is_refused(self, repo):
        with pytest.raises(ValueError, match="mode"):
            OmniaInferSettings(repo).remember(mode="tpu")
