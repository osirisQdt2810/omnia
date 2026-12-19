"""What a hint may ask beyond the speech model, over the provider hub."""

from __future__ import annotations

from types import SimpleNamespace

from omnia.core.intelligence.providers.infer.hearing import ScoreSheet
from omnia.core.intelligence.providers.presets import AIChoice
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
        return SimpleNamespace(
            weigh=lambda audio, cands, language: ScoreSheet(
                (-1.0,) * len(cands), ((),) * len(cands), ("p",), "espeak-ipa"
            )
        )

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


def test_the_sheet_carries_what_a_sounds_model_heard():
    hub = _Hub()
    aids = HintAids.of(
        lambda: hub,
        VoiceAnswerSettings(scoring_provider="custom:home", scoring_model="wav2vec2"),
    )

    sheet = aids.sheet(b"wav", ["pounce"], "en")

    assert sheet.by_sounds and sheet.heard == ("p",) and sheet.scores == (-1.0,)


def test_no_scoring_model_chosen_is_no_scorer():
    aids = HintAids.of(lambda: _Hub(), VoiceAnswerSettings())
    assert aids.scorer is None and aids.sheet is None and aids.sound_alikes is not None


class TestScoringWith:
    """A note type's or card's own Scoring model (ADR-115): the same aids, its scorer."""

    def test_a_scope_s_own_choice_builds_its_scorer(self):
        hub = _Hub()
        aids = HintAids.of(lambda: hub, VoiceAnswerSettings())
        own = aids.scoring_with(AIChoice("custom:home", "whisper-small", "gpu"))

        assert own.sound_alikes is aids.sound_alikes
        own.scorer(b"wav", ["a"], "en")
        assert hub.calls == [("scorer", "custom:home", "whisper-small", "gpu")]

    def test_a_blank_choice_is_no_scorer(self):
        aids = HintAids.of(lambda: _Hub(), VoiceAnswerSettings())
        assert aids.scoring_with(AIChoice()).scorer is None

    def test_aids_that_cannot_build_one_stay_as_they_are(self):
        aids = HintAids(scorer=lambda audio, candidates, language: [0.0])
        assert aids.scoring_with(AIChoice("custom:home", "whisper")) is aids
