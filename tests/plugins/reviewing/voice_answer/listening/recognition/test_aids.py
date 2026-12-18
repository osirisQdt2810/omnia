"""What a hint may ask beyond the speech model, over the provider hub."""

from __future__ import annotations

from types import SimpleNamespace

from omnia.plugins.reviewing.voice_answer.config import VoiceAnswerSettings
from omnia.plugins.reviewing.voice_answer.listening.recognition import HintAids


class _Hub:
    def __init__(self):
        self.calls = []

    def sound_alikes(self):
        return SimpleNamespace(
            neighbours=lambda w, n, lang: self._log("near", w, n, lang)
            or ["pounds", "bounce"][:n]
        )

    def transcript_scorer(self, provider, model, mode):
        self.calls.append(("scorer", provider, model, mode))
        return SimpleNamespace(score=lambda audio, cands, language: [-1.0] * len(cands))

    def _log(self, *call):
        self.calls.append(call)


def test_sound_alikes_and_the_scoring_model_go_through_the_hub():
    hub = _Hub()
    aids = HintAids.of(
        lambda: hub,
        VoiceAnswerSettings(
            scoring_provider="custom:home",
            scoring_model="whisper-base",
            scoring_mode="cpu",
        ),
    )

    assert list(aids.sound_alikes("pounce", 1, "en")) == ["pounds"]
    assert list(aids.scorer(b"wav", ["a", "b"], "en")) == [-1.0, -1.0]
    assert hub.calls == [
        ("near", "pounce", 1, "en"),
        ("scorer", "custom:home", "whisper-base", "cpu"),
    ]


def test_no_scoring_model_chosen_is_no_scorer():
    aids = HintAids.of(lambda: _Hub(), VoiceAnswerSettings())
    assert aids.scorer is None and aids.sound_alikes is not None
