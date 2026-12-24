"""``[assistant]``: "Use my collection" on unless turned off, card contents off unless on."""

from __future__ import annotations

import pytest

from omnia.core.components.config.repository import ConfigRepository
from omnia.core.components.config.storage import TomlConfigLoader
from omnia.core.intelligence.assistant import AssistantSettings


@pytest.fixture
def repo(tmp_path) -> ConfigRepository:
    return ConfigRepository(TomlConfigLoader(tmp_path))


class TestShareSetup:
    def test_on_by_default(self, repo):
        assert AssistantSettings(repo).share_setup() is True

    def test_turned_off_and_on(self, repo):
        settings = AssistantSettings(repo)

        settings.set_share_setup(False)
        assert settings.share_setup() is False

        settings.set_share_setup(True)
        assert settings.share_setup() is True

    def test_a_key_another_build_wrote_survives(self, repo):
        repo.update_section("assistant", {"future": 1})

        AssistantSettings(repo).set_share_setup(False)

        assert repo.raw_section("assistant") == {"future": 1, "share_setup": False}

    def test_a_value_that_is_not_a_bool_reads_as_on(self, repo):
        repo.update_section("assistant", {"share_setup": "maybe"})

        assert AssistantSettings(repo).share_setup() is True

    def test_it_lives_in_the_synced_collection(self, repo):
        assert repo._file_for("assistant") == "features.toml"


class TestReadMyCards:
    """ "Let the Assistant read my cards" (ADR-070), stored under the old key ``include_cards``."""

    def test_on_by_default(self, repo):
        assert AssistantSettings(repo).include_cards() is True

    def test_a_learner_who_turned_the_old_switch_off_keeps_it_off(self, repo):
        repo.update_section("assistant", {"include_cards": False})

        assert AssistantSettings(repo).include_cards() is False

    def test_turned_off_beside_the_share_switch(self, repo):
        settings = AssistantSettings(repo)
        settings.set_share_setup(False)

        settings.set_include_cards(False)

        assert repo.raw_section("assistant") == {
            "share_setup": False,
            "include_cards": False,
        }

    def test_a_value_that_is_not_a_bool_reads_as_the_default(self, repo):
        repo.update_section("assistant", {"include_cards": "yes"})

        assert AssistantSettings(repo).include_cards() is True


class TestLiveTranscription:
    """ "Live transcription" (ADR-120): on unless turned off, beside the other switches."""

    def test_on_by_default(self, repo):
        assert AssistantSettings(repo).live_transcription() is True

    def test_turned_off_and_on_beside_the_others(self, repo):
        settings = AssistantSettings(repo)
        settings.set_share_setup(False)
        settings.set_live_transcription(False)

        assert settings.live_transcription() is False
        assert repo.raw_section("assistant") == {
            "share_setup": False,
            "live_transcription": False,
        }
        settings.set_live_transcription(True)
        assert settings.live_transcription() is True

    def test_a_value_that_is_not_a_bool_reads_as_on(self, repo):
        repo.update_section("assistant", {"live_transcription": "no"})
        assert AssistantSettings(repo).live_transcription() is True


class TestThePanelAboutTheCard:
    def test_its_button_key_and_width_have_defaults(self, repo):
        settings = AssistantSettings(repo)

        assert settings.card_button() is True
        assert settings.card_shortcut() == "Ctrl+Shift+E"
        assert settings.panel_width() == 380

    def test_each_is_remembered_an_empty_key_too(self, repo):
        settings = AssistantSettings(repo)
        settings.set_card_button(False)
        settings.set_card_shortcut("")
        settings.set_panel_width(500)

        again = AssistantSettings(repo)
        assert (again.card_button(), again.card_shortcut(), again.panel_width()) == (
            False,
            "",
            500,
        )
