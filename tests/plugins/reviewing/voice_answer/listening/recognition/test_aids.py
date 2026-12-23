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


class _PresetHub:
    """A hub with Voice Answer's own speech model ``preset``; ``scoring`` are the
    ``(endpoint, model)`` pairs it knows score (their endpoint's catalog read, no refusal).
    """

    def __init__(self, preset: AIChoice, scoring=()):
        self.preset, self.scored = preset, []
        self.scoring, self.asked = set(scoring), []

    def preset_choice(self, kind):
        return self.preset

    def can_score(self, provider, model):
        self.asked.append((provider, model))
        return (provider, model) in self.scoring

    def transcript_scorer(self, provider, model, mode):
        self.scored.append((provider, model, mode))
        return SimpleNamespace(
            weigh=lambda audio, cands, language: ScoreSheet((-1.0,) * len(cands))
        )


def _aids_with(preset: AIChoice, scoring=(), **settings):
    hub = _PresetHub(preset, scoring)
    return HintAids.of(lambda: hub, VoiceAnswerSettings(**settings)), hub


MAC = AIChoice("custom:mac", "whisper-large-v3", "gpu")
SERVER = {"scoring_provider": "custom:server", "scoring_model": "whisper-large-v3"}


class TestEndpointsApart:
    def test_a_scoring_model_on_another_endpoint_than_the_speech_model_is_named(self):
        aids, _hub = _aids_with(MAC, **SERVER)

        assert aids.endpoints_apart(aids.speech(AIChoice())) == (
            "custom:mac",
            "custom:server",
        )

    def test_a_card_s_own_speech_model_is_the_one_compared(self):
        aids, _hub = _aids_with(MAC, **SERVER)
        own = AIChoice("custom:server", "whisper-large-v3")

        assert aids.endpoints_apart(aids.speech(own)) is None

    def test_an_unknown_speech_endpoint_is_never_called_apart(self):
        aids, _hub = _aids_with(AIChoice(), **SERVER)

        assert aids.endpoints_apart(aids.speech(AIChoice())) is None


class TestScoringByDefault:
    """With no Scoring model chosen, the speech model scores only where its endpoint is known
    to let it (its catalog lists ``score``, and it has not refused): never a guess by name.
    """

    def test_a_speech_model_its_endpoint_s_catalog_says_scores_is_the_scorer(self):
        aids, hub = _aids_with(MAC, scoring={("custom:mac", "whisper-large-v3")})
        assert aids.scorer is None

        scored = aids.scoring_by_default(aids.speech(AIChoice()), by_sounds=False)
        scored.scorer(b"wav", ["a", "b"], "en")

        assert hub.asked == [("custom:mac", "whisper-large-v3")]
        assert hub.scored == [("custom:mac", "whisper-large-v3", "gpu")]
        assert scored.endpoints_apart(MAC) is None

    def test_a_whisper_model_on_a_server_with_no_scores_catalog_gets_no_scorer(self):
        # whisper.cpp, speaches or vLLM behind a custom endpoint: a Whisper model by name,
        # but no omnia-infer catalog saying it scores (and no /v1/audio/score to ask).
        box = AIChoice("custom:box", "whisper-large-v3")
        aids, hub = _aids_with(box)

        assert aids.scoring_by_default(box, by_sounds=False).scorer is None
        assert hub.asked == [("custom:box", "whisper-large-v3")] and not hub.scored

    def test_a_hub_that_cannot_say_gives_no_scorer(self):
        aids = HintAids.of(lambda: _Hub(), VoiceAnswerSettings())

        assert aids.scoring_by_default(MAC, by_sounds=False).scorer is None

    def test_by_sounds_needs_a_phoneme_model_so_the_speech_model_never_scores(self):
        aids, hub = _aids_with(MAC, scoring={("custom:mac", "whisper-large-v3")})

        assert aids.scoring_by_default(MAC, by_sounds=True).scorer is None
        assert hub.asked == []

    def test_a_chosen_scoring_model_is_kept(self):
        aids, hub = _aids_with(
            MAC, scoring={("custom:mac", "whisper-large-v3")}, **SERVER
        )

        aids.scoring_by_default(MAC, by_sounds=False).scorer(b"wav", ["a"], "en")

        assert hub.scored == [("custom:server", "whisper-large-v3", "")]
        assert hub.asked == []
