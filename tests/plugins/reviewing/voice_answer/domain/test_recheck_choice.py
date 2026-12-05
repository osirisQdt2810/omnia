"""The re-check model is always an explicit one: an older section translated on read."""

from __future__ import annotations

import pytest

from omnia.core.providers.errors import ProviderError
from omnia.core.providers.stt import LOCAL_STT_MODELS
from omnia.plugins.reviewing.voice_answer.domain.recheck_choice import RecheckChoice


class _Stt:
    def __init__(self, model: str) -> None:
        self.model = model


class _Hub:
    """Voice Answer's provider view: its own engine, and the builtin one's set size."""

    def __init__(self, own: str, builtin: str = "base.en") -> None:
        self.own, self.builtin = own, builtin

    def stt(self, *, provider="", model=""):
        return _Stt(self.builtin if provider == "faster_whisper" else self.own)


class TestWhatAStoredChoiceMeans:
    def test_the_next_size_up_becomes_the_size_one_up_from_this_computers(self):
        assert RecheckChoice.of("", "", "small.en") == RecheckChoice(
            "faster_whisper", "medium.en"
        )

    def test_an_old_builtin_size_stays_that_size(self):
        assert RecheckChoice.of("", "large-v3", "small.en") == RecheckChoice(
            "faster_whisper", "large-v3"
        )

    def test_a_size_this_build_does_not_have_is_not_guessed_at(self):
        assert RecheckChoice.of("", "huge-v9", "small") == RecheckChoice(
            "faster_whisper", "medium"
        )

    def test_the_largest_size_has_nothing_larger_so_it_stays_the_largest(self):
        largest = LOCAL_STT_MODELS[-1]

        assert RecheckChoice.of("", "", largest).model == largest

    def test_an_unknown_size_never_preselects_the_largest_download(self):
        # The broken-hub path: the engine's default (small.en) stands in for this computer's.
        assert RecheckChoice.of("", "", "").model == "medium.en"

    def test_a_remote_choice_is_kept_as_it_is(self):
        assert RecheckChoice.of("custom:infer", " whisper-large-v3 ", "small") == (
            RecheckChoice("custom:infer", "whisper-large-v3")
        )

    def test_a_remote_choice_may_leave_the_model_to_the_endpoint(self):
        assert RecheckChoice.of("openai", "", "small") == RecheckChoice("openai", "")

    def test_it_is_stored_under_the_two_settings_keys(self):
        assert RecheckChoice("openai", "whisper-1").to_values() == {
            "recheck_provider": "openai",
            "recheck_model": "whisper-1",
        }


class TestThisComputersSize:
    def test_voice_answers_own_builtin_size(self):
        assert RecheckChoice.machine_model(_Hub("small.en")) == "small.en"

    def test_a_remote_engine_falls_back_to_the_builtin_engines_size(self):
        assert RecheckChoice.machine_model(_Hub("whisper-1", "base.en")) == "base.en"

    def test_a_hub_that_cannot_build_says_nothing_rather_than_refusing(self):
        class _Broken:
            def stt(self, **_kwargs):
                raise ProviderError("Unknown provider: gone")

        assert RecheckChoice.machine_model(_Broken()) == ""

    @pytest.mark.parametrize(
        ("own", "expected"), [("small.en", "medium.en"), ("whisper-1", "small.en")]
    )
    def test_stored_reads_the_size_off_the_hub(self, own, expected):
        assert RecheckChoice.stored("", "", _Hub(own)).model == expected
