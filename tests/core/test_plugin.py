"""``Component``'s model hooks: the models a component's settings name, and each falling back
when its model is removed from an endpoint (🔑 Keys → 🗑)."""

from __future__ import annotations

import pytest
from pydantic import Field

from omnia.core.components.config.base import PersistedModel
from omnia.core.intelligence.providers.presets import AIChoice, ModelPlace
from omnia.core.language.i18n import Text
from omnia.core.plugin import FeaturePlugin


class _Settings(PersistedModel):
    sound_provider: str = ""
    sound_model: str = Field(
        "",
        title=Text("Speaks with", "Đọc bằng"),
        renders_as="model_source",
        model_kind="tts",
        provider_key="sound_provider",
        offers_default=True,
    )
    other: int = 1


class _Speaker(FeaturePlugin):
    id = "speaker"
    name = "Speaker"
    config_model = _Settings

    def on_enable(self, ctx):  # pragma: no cover - never enabled here
        pass

    def on_disable(self, ctx):  # pragma: no cover
        pass


class _ListenerSettings(PersistedModel):
    """A ``model_source`` that keeps where an endpoint runs its model (``mode_key``)."""

    heard_provider: str = ""
    heard_mode: str = ""
    heard_model: str = Field(
        "",
        title=Text("Hears with", "Nghe bằng"),
        renders_as="model_source",
        model_kind="stt",
        provider_key="heard_provider",
        mode_key="heard_mode",
    )


class _Listener(FeaturePlugin):
    id = "listener"
    name = "Listener"
    config_model = _ListenerSettings

    def on_enable(self, ctx):  # pragma: no cover - never enabled here
        pass

    def on_disable(self, ctx):  # pragma: no cover
        pass


class TestModelPlaces:
    def test_none_while_no_model_is_chosen(self, config_repo):
        assert _Speaker().model_places(config_repo) == []

    def test_a_model_source_field_is_a_place(self, config_repo):
        config_repo.update_section(
            "speaker", {"sound_provider": "custom:gpu", "sound_model": "kokoro-82m"}
        )

        (place,) = _Speaker().model_places(config_repo)

        assert (place.source, place.owner, place.key, place.kind) == (
            "component",
            "speaker",
            "sound_model",
            "tts",
        )
        assert place.choice == AIChoice("custom:gpu", "kokoro-82m")
        assert str(place.label) == "Speaker · Speaks with"
        assert place.label.vi == "Speaker · Đọc bằng"
        # It offers Omnia's default: that is what it falls back to.
        assert place.after is ModelPlace.TO_DEFAULT

    @pytest.mark.parametrize("missing", ["sound_provider", "sound_model"])
    def test_half_a_choice_is_no_place(self, config_repo, missing):
        values = {"sound_provider": "custom:gpu", "sound_model": "kokoro-82m"}
        config_repo.update_section("speaker", {**values, missing: ""})

        assert _Speaker().model_places(config_repo) == []

    def test_a_place_carries_the_mode_its_model_runs_in(self, config_repo):
        config_repo.update_section(
            "listener",
            {
                "heard_provider": "custom:gpu",
                "heard_model": "whisper-small.en",
                "heard_mode": "gpu",
            },
        )

        (place,) = _Listener().model_places(config_repo)

        assert place.choice == AIChoice("custom:gpu", "whisper-small.en", "gpu")
        # It offers no default: it falls back to naming no model.
        assert place.after is ModelPlace.TO_NOT_SET


class TestWithoutModel:
    def test_the_choice_is_blanked_and_everything_else_kept(self, config_repo):
        config_repo.update_section(
            "speaker",
            {"sound_provider": "custom:gpu", "sound_model": "kokoro-82m", "other": 5},
        )
        speaker = _Speaker()
        (place,) = speaker.model_places(config_repo)

        speaker.without_model(config_repo, place)

        section = config_repo.raw_section("speaker")
        assert (section["sound_provider"], section["sound_model"]) == ("", "")
        assert section["other"] == 5
        assert speaker.model_places(config_repo) == []

    def test_the_mode_is_blanked_with_the_choice(self, config_repo):
        config_repo.update_section(
            "listener",
            {
                "heard_provider": "custom:gpu",
                "heard_model": "whisper-small.en",
                "heard_mode": "gpu",
            },
        )
        listener = _Listener()
        (place,) = listener.model_places(config_repo)

        listener.without_model(config_repo, place)

        section = config_repo.raw_section("listener")
        assert (
            section["heard_provider"],
            section["heard_model"],
            section["heard_mode"],
        ) == ("", "", "")


class TestScopeSchema:
    def test_a_scope_s_form_draws_the_feature_s_rows_by_default(self, config_repo):
        plugin = _Speaker()
        assert plugin.scope_schema(config_repo, {"other": 2}) == plugin.config_schema(
            config_repo
        )
