"""Tests for ``core/reviewer/side``: the two reviewer sides, how an unknown one reads, and a card
asked in steps found and followed by name."""

from __future__ import annotations

import types
from typing import Any, Optional

import pytest

from omnia.core.reviewer.side import (
    ANSWER,
    QUESTION,
    SIDES,
    CardSteps,
    SpokenStep,
    normalize_side,
)


class FakeSteps(CardSteps):
    """Asks card 7 in steps: records each turn and what it is told; ``on_turn`` reacts."""

    owner = "steps"

    def __init__(self, card_id: int = 7, side: Optional[str] = None) -> None:
        self.card_id = card_id
        self.now = side
        self.turns: list[Optional[SpokenStep]] = []
        self.seconds: list[int] = []
        self.heard: list[bool] = []
        self.phases: list[str] = []
        self.no_mark = False
        self.closed = 0
        self.asked_now = 0
        self.right: Optional[bool] = None
        self.context_text = ""
        self.on_turn: Any = lambda: None
        self.said = True
        self.plays_only = False

    def asks(self, card: Any) -> bool:
        return getattr(card, "id", None) == self.card_id and self.right is None

    @property
    def side(self) -> Optional[str]:
        return self.now

    @property
    def context(self) -> str:
        return self.context_text

    @property
    def aloud(self) -> bool:
        return self.said

    @property
    def timed_only(self) -> bool:
        return self.plays_only

    def go_on(self, spoken: Optional[SpokenStep] = None) -> None:
        self.turns.append(spoken)
        self.on_turn()

    def ask_now(self) -> None:
        self.asked_now += 1

    def speaking(self) -> None:
        self.phases.append("speaking")

    def checking(self) -> None:
        self.phases.append("checking")

    def unmarked(self, card: Any) -> bool:
        return self.no_mark

    def deaf(self) -> None:
        self.closed += 1

    def listening(self, *, again: bool = False) -> None:
        self.heard.append(again)

    def counting(self, seconds: int) -> None:
        self.seconds.append(seconds)

    def right_throughout(self, card: Any) -> Optional[bool]:
        return self.right if getattr(card, "id", None) == self.card_id else None

    def show(self, card: Any, side: Optional[str]) -> None:
        """The step on ``card`` is on ``side`` now."""
        self.now = side
        CardSteps.changed(card)


@pytest.fixture
def steps():
    fake = FakeSteps()
    fake.publish()
    yield fake
    fake.withdraw()


class TestSides:
    def test_the_words_are_the_reviewers_own(self):
        assert (QUESTION, ANSWER) == ("question", "answer")
        assert SIDES == (QUESTION, ANSWER)

    def test_a_known_side_is_kept(self):
        assert normalize_side(ANSWER) == ANSWER

    def test_anything_else_reads_as_the_question_side(self):
        for value in ("transition", "", None, ["answer"]):
            assert normalize_side(value) == QUESTION


class TestACardAskedInSteps:
    def test_only_its_own_card_is(self, steps):
        assert CardSteps.of(types.SimpleNamespace(id=7)) is steps
        assert CardSteps.of(types.SimpleNamespace(id=8)) is None
        assert CardSteps.of(None) is None

    def test_withdrawn_every_card_is_an_ordinary_one(self, steps):
        steps.withdraw()

        assert CardSteps.of(types.SimpleNamespace(id=7)) is None

    def test_an_old_asker_withdrawing_leaves_the_new_one(self, steps):
        new = FakeSteps()
        new.publish()
        steps.withdraw()

        assert CardSteps.of(types.SimpleNamespace(id=7)) is new
        new.withdraw()

    def test_one_that_cannot_say_whether_answers_are_marked_holds_nothing(
        self, monkeypatch
    ):
        steps = FakeSteps()
        steps.no_mark = True
        steps.publish()
        try:
            assert CardSteps.any_unmarked(object())

            monkeypatch.setattr(steps, "unmarked", lambda _card: 1 / 0)
            assert not CardSteps.any_unmarked(object())
        finally:
            steps.withdraw()

    def test_an_asker_that_raises_costs_its_steps_not_the_card(
        self, steps, monkeypatch
    ):
        def broken(_card):
            raise RuntimeError("boom")

        monkeypatch.setattr(steps, "asks", broken)

        assert CardSteps.of(types.SimpleNamespace(id=7)) is None

    def test_whether_all_was_right_is_only_said_of_a_card_it_asked(self, steps):
        assert CardSteps.all_right(types.SimpleNamespace(id=7)) is None
        steps.right = False

        assert CardSteps.all_right(types.SimpleNamespace(id=7)) is False
        assert CardSteps.all_right(types.SimpleNamespace(id=8)) is None


class TestFollowingTheSteps:
    def test_each_follower_is_told_and_one_failing_does_not_stop_the_rest(self):
        told: list = []

        def broken(_card):
            raise RuntimeError("boom")

        CardSteps.follow("broken", broken)
        CardSteps.follow("clock", told.append)
        try:
            CardSteps.changed("card")
        finally:
            CardSteps.unfollow("broken")
            CardSteps.unfollow("clock")
        CardSteps.changed("card")

        assert told == ["card"]

    def test_who_speaks_is_told_before_who_waits_for_silence(self):
        told: list[str] = []
        CardSteps.follow("clock", lambda _card: told.append("clock"))
        CardSteps.follow("voice", lambda _card: told.append("voice"), speaks=True)
        try:
            CardSteps.changed("card")
        finally:
            CardSteps.unfollow("clock")
            CardSteps.unfollow("voice")

        assert told == ["voice", "clock"]


class TestWhereTheLearnerIs:
    def test_whoever_asks_the_card_tells_and_nobody_else(self):
        steps = FakeSteps()
        steps.progress = lambda card: "1. Day" if card.id == 7 else ""  # type: ignore
        steps.publish()
        try:
            assert CardSteps.progress_of(types.SimpleNamespace(id=7)) == "1. Day"
            assert CardSteps.progress_of(types.SimpleNamespace(id=8)) == ""
        finally:
            steps.withdraw()

    def test_one_that_fails_costs_only_what_it_would_say(self):
        steps = FakeSteps()
        steps.progress = lambda card: 1 / 0  # type: ignore
        steps.publish()
        try:
            assert CardSteps.progress_of(types.SimpleNamespace(id=7)) == ""
        finally:
            steps.withdraw()
