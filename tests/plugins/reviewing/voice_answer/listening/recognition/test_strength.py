"""Bias recognition's levels: reading a stored one, the switch it replaced, and which the chosen
models cannot use."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from omnia.core.intelligence.providers.presets import AIChoice
from omnia.plugins.reviewing.voice_answer.config import VoiceAnswerSettings
from omnia.plugins.reviewing.voice_answer.listening.recognition.strength import (
    ACOUSTIC,
    FULL,
    LEAD_IN,
    LIGHT,
    OFF,
    PROMPTED,
    SOUND_ALIKES,
    STRENGTHS,
    WEIGHED,
    WORD_LIST,
    HintAvailability,
    HintStrength,
)


class TestTheLevels:
    def test_they_run_by_increasing_hint(self):
        assert STRENGTHS == (
            OFF,
            ACOUSTIC,
            LIGHT,
            LEAD_IN,
            SOUND_ALIKES,
            WORD_LIST,
            FULL,
        )
        assert {LIGHT, LEAD_IN, SOUND_ALIKES, WORD_LIST, FULL} == PROMPTED
        assert {ACOUSTIC, WORD_LIST} == WEIGHED

    @pytest.mark.parametrize("stored", ["", "loud", None])
    def test_a_level_this_build_does_not_know_reads_as_full(self, stored):
        assert HintStrength.of(stored) == FULL


class TestTheFormerSwitch:
    def test_on_reads_as_full_and_off_as_off(self):
        assert (
            HintStrength.migrated({"bias_recognition": True})["hint_strength"] == FULL
        )
        assert (
            HintStrength.migrated({"bias_recognition": False})["hint_strength"] == OFF
        )

    def test_a_stored_level_wins_over_the_switch(self):
        values = {"bias_recognition": False, "hint_strength": LIGHT}
        assert HintStrength.migrated(values)["hint_strength"] == LIGHT

    def test_nothing_stored_is_left_to_the_default(self):
        assert HintStrength.migrated({}) == {}
        assert VoiceAnswerSettings().hint_strength == FULL

    def test_the_settings_read_it_before_parsing(self):
        assert VoiceAnswerSettings(bias_recognition=False).hint_strength == OFF


class TestPrompts:
    @pytest.mark.parametrize(
        "model",
        [
            "whisper-small.en",
            "distil-whisper-small.en",
            "",
            "whisper-1",
            "gpt-4o-transcribe",
        ],
    )
    def test_whisper_and_unknown_models_read_a_prompt(self, model):
        assert HintStrength.reads_prompt(model)

    @pytest.mark.parametrize(
        "model",
        [
            "parakeet-tdt-0.6b-v2",
            "moonshine-base",
            "wav2vec2-phonemes-large",
            "distil-whisper-medium.en",
            "distil-whisper-large-v3",
        ],
    )
    def test_models_that_read_none(self, model):
        assert not HintStrength.reads_prompt(model)


class TestAvailability:
    def test_a_whisper_model_with_an_endpoint_can_use_every_level(self):
        assert HintAvailability("whisper-small.en", endpoints=True).reasons() == {}

    def test_a_model_without_prompts_greys_the_prompted_levels(self):
        reasons = HintAvailability("parakeet-tdt-0.6b-v2", endpoints=True).reasons()
        assert set(reasons) == PROMPTED
        assert "parakeet-tdt-0.6b-v2" in reasons[LIGHT]
        assert reasons[WORD_LIST].startswith("parakeet-tdt-0.6b-v2 reads no prompt")
        assert "heard as the Acoustic check" in reasons[WORD_LIST]

    def test_no_endpoint_greys_the_levels_that_ask_one(self):
        reasons = HintAvailability("whisper-1", endpoints=False).reasons()
        assert set(reasons) == {ACOUSTIC, SOUND_ALIKES, WORD_LIST}
        assert reasons[ACOUSTIC] == reasons[WORD_LIST]
        assert reasons[ACOUSTIC].startswith("No scoring model available")


class _Repo:
    def __init__(self, choice=None, provider="", endpoint_model="", custom=()):
        self.choice = choice or AIChoice()
        self._stt = SimpleNamespace(provider=provider, endpoint_model=endpoint_model)
        self._custom = list(custom)

    def llm_settings(self):
        return SimpleNamespace(
            custom_providers=lambda: self._custom,
            endpoint_models=lambda p, k: ["card-model"] if p else [],
        )

    def stt_settings(self):
        return self._stt

    def ai_preset(self, plugin_id):
        return SimpleNamespace(choice=lambda kind: self.choice)


class TestReadingTheModels:
    def test_the_feature_s_own_choice_wins(self):
        repo = _Repo(
            AIChoice("custom:home", "parakeet-tdt-0.6b-v2"), custom=["custom:home"]
        )
        assert HintAvailability.read(repo, "voice_answer") == HintAvailability(
            "parakeet-tdt-0.6b-v2", True
        )

    def test_omnia_s_default_endpoint_model_is_read_next(self):
        repo = _Repo(provider="custom:home", endpoint_model="moonshine-base")
        assert (
            HintAvailability.read(repo, "voice_answer").speech_model == "moonshine-base"
        )

    def test_else_the_endpoint_card_s_model(self):
        repo = _Repo(AIChoice("custom:home", ""), provider="openai")
        assert HintAvailability.read(repo, "voice_answer").speech_model == "card-model"

    def test_settings_that_cannot_be_read_grey_nothing(self):
        assert HintAvailability.read(object(), "voice_answer").reasons() == {}

    def test_a_scope_s_own_speech_model_wins_over_the_feature_s(self):
        repo = _Repo(
            AIChoice("custom:home", "whisper-small.en"), custom=["custom:home"]
        )
        own = AIChoice("custom:home", "parakeet-tdt-0.6b-v2")

        availability = HintAvailability.read(repo, "voice_answer", own)

        assert availability == HintAvailability("parakeet-tdt-0.6b-v2", True)
        assert set(availability.reasons()) == PROMPTED

    def test_a_blank_own_choice_reads_the_feature_s(self):
        repo = _Repo(AIChoice("custom:home", "moonshine-base"))
        assert (
            HintAvailability.read(repo, "voice_answer", AIChoice()).speech_model
            == "moonshine-base"
        )
