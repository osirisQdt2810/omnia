"""``feedback/fit/card``: the card's own speech and Scoring models and its level picker, as the
Pronunciation check uses them (ADR-115)."""

from __future__ import annotations

from omnia.plugins.reviewing.voice_answer.feedback.fit import (
    CheckCard,
    FitAnswer,
    FitLevels,
)
from tests.plugins.reviewing.voice_answer.feedback.fit.test_levels import _Cards, _Stt
from tests.plugins.reviewing.voice_answer.feedback.fit.test_scoring import (
    _Async,
    _Scorer,
)


class _Hub:
    def __init__(self) -> None:
        self.pins: list[dict] = []
        self.speech = _Stt()

    def stt(self, **pin):
        self.pins.append(pin)
        return self.speech


class _Pinned(_Cards):
    def speech_pin(self, card):
        return {"provider": "custom:home", "model": "whisper-small", "mode": "cpu"}


def _check_card(cards=None, hub=None) -> tuple[CheckCard, _Hub]:
    hub = hub or _Hub()
    return CheckCard(lambda: cards, lambda: hub, _Async()), hub


class TestTheModels:
    def test_the_card_s_own_speech_model_hears_the_take(self):
        check_card, hub = _check_card(_Pinned())
        check_card.speech(object())
        assert hub.pins == [
            {"provider": "custom:home", "model": "whisper-small", "mode": "cpu"}
        ]

    def test_without_a_card_reader_the_shared_one_and_no_scorer(self):
        check_card, hub = _check_card(None)
        check_card.speech(object())
        assert hub.pins == [{}]
        assert check_card.scorer(object()) is None
        assert check_card.levels(object(), b"wav", "en") is None

    def test_the_fit_is_weighed_by_the_card_s_scoring_model(self):
        scorer = _Scorer()
        check_card, _hub = _check_card(_Cards(scorer=scorer))
        assert check_card.scorer(object()) is scorer


class TestHearingALevel:
    def _hear(self, level: str, scorer):
        cards = _Cards(level, scorer=scorer)
        check_card, _hub = _check_card(cards)
        levels = check_card.levels(object(), b"RIFF-take", "en")
        assert isinstance(levels, FitLevels)
        fit = check_card.fit(object(), b"RIFF-take")
        changes: list[int] = []
        check_card.hear(
            levels,
            fit,
            FitAnswer("pounce", (), "en"),
            object(),
            lambda: changes.append(1),
        )
        return levels, fit, changes

    def test_the_acoustic_check_is_heard_then_weighed(self):
        scorer = _Scorer(0.42)
        levels, fit, changes = self._hear("acoustic", scorer)

        assert levels.text() == "Pounds."
        assert (b"RIFF-take", ["Pounds.", "Pounce."], "en") in scorer.calls
        block = fit.block(FitAnswer("pounce", (), "en"), levels.text())
        assert block is not None and block["meters"][0]["percent"] == 42
        assert changes

    def test_any_other_level_is_heard_and_not_weighed(self):
        """Only the Acoustic check shows a meter (TODO 41)."""
        scorer = _Scorer(0.42)
        levels, _fit, changes = self._hear("off", scorer)

        assert levels.text() == "Pounds." and changes
        assert scorer.calls == []
