"""What a round does at review: accepted answers, a Level-2 item's sound, the ladder."""

from __future__ import annotations

import json
import types
from typing import Optional

from omnia.core.language.notes.items import Item
from omnia.core.reviewer.answer_events import AnswerEvents
from omnia.core.reviewer.web_injector import WebInjector
from omnia.core.system import anki_compat
from omnia.plugins.reviewing.word_mastery.overlay.builder import OverlayQuestion
from omnia.plugins.reviewing.word_mastery.overlay.rounds import ReviewRound
from omnia.plugins.reviewing.word_mastery.quiz import AnswerText
from omnia.plugins.reviewing.word_mastery.stages.forms import AnswerForm
from omnia.plugins.reviewing.word_mastery.stages.levels import Round
from omnia.plugins.reviewing.word_mastery.stages.plan import ShowPlan
from omnia.plugins.reviewing.word_mastery.stages.template_spec import TemplateSpec

_SPEC = TemplateSpec.of(
    "mean2word",
    {
        "answer_field": "Word",
        "level_two": {"targets": [{"id": "a", "field": "Synonyms"}]},
    },
)


class _Speech:
    def __init__(self, cached: str = "") -> None:
        self.name = cached
        self.prepared: list[str] = []
        self.played: list[str] = []

    def cached(self, text: str) -> str:
        return self.name

    def prepare(self, text: str, then=None) -> None:
        self.prepared.append(text)

    def play(self, name: str) -> None:
        self.played.append(name)


def _plan(level: int = 2, clip: str = "", target: str = "a") -> ShowPlan:
    round_ = Round(
        level,
        AnswerForm.TYPE,
        "Word",
        AnswerText("hardy"),
        answers=("tough", "hardy"),
        badge="Synonym",
        target=target,
        item=Item("hardy (adj)", "hardy", clip),
        speak=True,
    )
    return ShowPlan(
        7, 1, _SPEC, AnswerForm.TYPE, forms=(AnswerForm.TYPE,), round=round_
    )


def _items_plan(answer: AnswerText) -> ShowPlan:
    round_ = Round(1, AnswerForm.CHOICE, "KeyPhrases", answer)
    return ShowPlan(
        7, 1, _SPEC, AnswerForm.CHOICE, forms=(AnswerForm.CHOICE,), round=round_
    )


def _rounds(plan: Optional[ShowPlan], speech=None, drawn=None):
    answers = AnswerEvents(WebInjector())
    rounds = ReviewRound(
        lambda card: plan,
        lambda card: drawn,
        answers,
        speech or _Speech(),
    )
    return rounds, answers


_CARD = types.SimpleNamespace(id=7, custom_data="")


class TestTheQuestion:
    def test_typing_accepts_every_item(self):
        drawn = OverlayQuestion(AnswerForm.TYPE, 7, AnswerText("hardy"), badge="Syn")
        rounds, answers = _rounds(_plan(), drawn=drawn)
        rounds.on_question(_CARD)
        assert answers.accepted.of(7) == ("tough", "hardy")

    def test_a_cue_pins_the_item(self):
        drawn = OverlayQuestion(AnswerForm.CUE, 7, AnswerText("hardy"))
        rounds, answers = _rounds(_plan(), drawn=drawn)
        rounds.on_question(_CARD)
        assert answers.accepted.of(7) == ("hardy",)

    def test_level_one_declares_nothing(self):
        rounds, answers = _rounds(_plan(level=1))
        rounds.on_question(_CARD)
        assert answers.accepted.of(7) == ()

    def test_a_level_one_answer_of_items_at_a_choice_declares_it_as_shown(self):
        answer = AnswerText.of_field("pay off || in the long run")
        plan = _items_plan(answer)
        for form, declared in (
            (AnswerForm.CHOICE, ("pay off · in the long run",)),
            (AnswerForm.CUE, ()),
            (AnswerForm.TYPE, ()),
        ):
            drawn = OverlayQuestion(form, 7, answer)
            rounds, answers = _rounds(plan, drawn=drawn)
            rounds.on_question(_CARD)
            assert answers.accepted.of(7) == declared


class TestTheSound:
    def test_the_items_clip(self):
        rounds, _a = _rounds(_plan(clip="hardy.mp3"))
        assert rounds.clip_for(_plan(clip="hardy.mp3").round) == "hardy.mp3"

    def test_a_spoken_copy_made_then_played_once_ready(self):
        speech = _Speech()
        rounds, _a = _rounds(_plan(), speech=speech)
        rounds.on_question(_CARD)
        assert speech.prepared == ["hardy"]
        speech.name = "_omnia_ms_x.mp3"
        rounds.on_answer_shown(_CARD)
        rounds.on_answer_shown(_CARD)
        assert speech.played == ["_omnia_ms_x.mp3"]

    def test_a_copy_ready_when_drawn_is_on_the_back_already(self):
        speech = _Speech("_omnia_ms_x.mp3")
        rounds, _a = _rounds(_plan(), speech=speech)
        rounds.on_question(_CARD)
        rounds.on_answer_shown(_CARD)
        assert speech.played == []
        assert rounds.clip_for(_plan().round) == "_omnia_ms_x.mp3"


class TestTheLadder:
    def _answer(self, monkeypatch, plan, ease, custom=""):
        staged: list = []
        card = types.SimpleNamespace(id=7, custom_data=custom)
        monkeypatch.setattr(
            anki_compat,
            "stage_answer_custom_data",
            lambda reviewer, e, key, value: staged.append((e, key, value)) or True,
        )
        rounds, _a = _rounds(plan)
        assert rounds.stage_ladder((True, ease), object(), card) == (True, ease)
        return staged

    def test_a_right_answer_moves_the_target_up(self, monkeypatch):
        staged = self._answer(monkeypatch, _plan(), 3, json.dumps({"omwv": "a2j"}))
        assert staged == [(3, "omwv", "a3j")]

    def test_a_miss_at_the_choice_goes_back_to_level_one(self, monkeypatch):
        assert self._answer(monkeypatch, _plan(), 2) == [(2, "omwv", "a0j")]

    def test_a_target_at_level_one_moves_back_up(self, monkeypatch):
        staged = self._answer(
            monkeypatch, _plan(level=1), 3, json.dumps({"omwv": "a0j"})
        )
        assert staged == [(3, "omwv", "a1j")]

    def test_a_round_with_no_target_writes_nothing(self, monkeypatch):
        assert self._answer(monkeypatch, _plan(target=""), 3) == []
        assert self._answer(monkeypatch, None, 3) == []
