"""The re-check model is always an explicit one: an older section translated on read."""

from __future__ import annotations

from omnia.core.intelligence.providers.errors import ProviderError
from omnia.core.intelligence.providers.presets import AIChoice
from omnia.plugins.reviewing.voice_answer.feedback.recheck_choice import RecheckChoice


class _Hub:
    """Voice Answer's provider view: its own speech-to-text preset."""

    def __init__(self, provider: str = "", model: str = "", mode: str = "") -> None:
        self._choice = AIChoice(provider, model, mode)

    def preset_choice(self, kind: str) -> AIChoice:
        assert kind == "stt"
        return self._choice


class TestWhatAStoredChoiceMeans:
    def test_an_explicit_choice_is_kept_as_it_is(self):
        assert RecheckChoice.of("custom:infer", " whisper-large-v3 ") == RecheckChoice(
            "custom:infer", "whisper-large-v3"
        )

    def test_a_choice_may_leave_the_model_to_the_endpoint(self):
        assert RecheckChoice.of("openai", "") == RecheckChoice("openai", "")

    def test_it_is_stored_under_its_three_settings_keys(self):
        assert RecheckChoice("custom:infer", "whisper-1", "gpu").to_values() == {
            "check_provider": "custom:infer",
            "check_model": "whisper-1",
            "check_mode": "gpu",
        }


class TestFallingBackToVoiceAnswersOwnChoice:
    def test_a_section_with_no_provider_follows_voice_answers_choice(self):
        hub = _Hub("openai", "whisper-1")
        assert RecheckChoice.stored("", "", hub) == RecheckChoice("openai", "whisper-1")

    def test_an_explicit_choice_wins_over_voice_answers_own(self):
        hub = _Hub("openai", "whisper-1")
        assert RecheckChoice.stored("custom:infer", "m", hub) == RecheckChoice(
            "custom:infer", "m"
        )

    def test_a_hub_that_cannot_answer_says_nothing_rather_than_refusing(self):
        class _Broken:
            def preset_choice(self, kind):
                raise ProviderError("Unknown provider: gone")

        assert RecheckChoice.stored("", "", _Broken()) == RecheckChoice("", "")

    def test_the_card_s_own_speech_model_comes_before_voice_answers(self):
        own = {"provider": "custom:home", "model": "base.en", "mode": "gpu"}
        hub = _Hub("openai", "whisper-1")
        assert RecheckChoice.stored("", "", hub, heard_with=own) == RecheckChoice(
            "custom:home", "base.en", "gpu"
        )
        assert RecheckChoice.stored("custom:infer", "m", hub, heard_with=own) == (
            RecheckChoice("custom:infer", "m")
        )


class TestTheMode:
    def test_an_explicit_choice_keeps_its_stored_mode(self):
        assert RecheckChoice.stored(
            "custom:infer", "m", _Hub(), "cpu"
        ) == RecheckChoice("custom:infer", "m", "cpu")

    def test_the_fallback_takes_voice_answers_own_mode(self):
        hub = _Hub("custom:infer", "whisper-small.en", "gpu")
        assert RecheckChoice.stored("", "", hub, "cpu") == RecheckChoice(
            "custom:infer", "whisper-small.en", "gpu"
        )

    def test_a_mode_that_is_not_one_is_dropped(self):
        assert RecheckChoice.of("custom:infer", "m", "tpu").mode == ""
