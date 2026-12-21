"""The spoken-answer seam (ADR-124) with a fake provider: a consumer finds it by name only
while it is offered, each ask hands one outcome back, and what an outcome says."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any, Optional

from omnia.core.components import services
from omnia.core.reviewer.spoken_answer import (
    CORRECT,
    INCORRECT,
    NO_ANSWER,
    SPOKEN_ANSWERS,
    ExpectedAnswer,
    SpokenAnswers,
    SpokenOutcome,
)


class FakeSpokenAnswers(SpokenAnswers):
    """Answers each ask with the next of ``heard``: right when it is the expected word."""

    def __init__(
        self, heard: list[str], answering: frozenset[tuple[str, str]] = frozenset()
    ):
        self.heard = list(heard)
        self.asked: list[ExpectedAnswer] = []
        self.cancels = 0
        self.answering = answering

    def ask(
        self,
        card: Any,
        expected: ExpectedAnswer,
        done: Callable[[SpokenOutcome], None],
    ) -> None:
        self.asked.append(expected)
        said = self.heard.pop(0)
        right = said == expected.text
        done(
            SpokenOutcome(said, 1.0 if right else 0.0, CORRECT if right else INCORRECT)
        )

    def cancel(self) -> None:
        self.cancels += 1

    def ease_for(self, card: Any, score: float) -> Optional[int]:
        return 3 if score >= 0.8 else 1

    def bands(self, card: Any) -> str:
        return "Again < 80% ≤ Good"

    def answers_card(self, note_type: str, card: str) -> bool:
        return (note_type, card) in self.answering


class TestTheService:
    def test_nothing_offered_reads_none(self):
        assert SpokenAnswers.lookup() is None

    def test_a_consumer_finds_the_provider_by_name_while_it_is_offered(self):
        provider = FakeSpokenAnswers([])

        provider.publish()
        try:
            assert services.lookup(SPOKEN_ANSWERS) is provider
            assert SpokenAnswers.lookup() is provider
        finally:
            provider.withdraw()

        assert SpokenAnswers.lookup() is None

    def test_withdrawing_an_old_provider_leaves_the_new_one(self):
        old, new = FakeSpokenAnswers([]), FakeSpokenAnswers([])
        old.publish()
        new.publish()

        old.withdraw()

        assert SpokenAnswers.lookup() is new
        new.withdraw()

    def test_something_else_under_the_name_is_not_a_provider(self):
        services.provide(SPOKEN_ANSWERS, object())
        try:
            assert SpokenAnswers.lookup() is None
        finally:
            services.revoke(SPOKEN_ANSWERS)


class TestAnAsk:
    def test_each_ask_hands_back_one_outcome_for_its_word(self):
        provider = FakeSpokenAnswers(["sturdy", "weak"])
        outcomes: list[SpokenOutcome] = []

        provider.ask(None, ExpectedAnswer("sturdy", ("syn.mp3",)), outcomes.append)
        provider.ask(None, ExpectedAnswer("fragile"), outcomes.append)

        assert [(o.heard, o.right) for o in outcomes] == [
            ("sturdy", True),
            ("weak", False),
        ]
        assert provider.asked[0].prompt == ("syn.mp3",)
        assert provider.asked[1].prompt == ()


class TestAnOutcome:
    def test_a_failed_turn_is_no_answer_scoring_zero_with_why(self):
        failed = SpokenOutcome.failed("no microphone")

        assert (failed.heard, failed.score, failed.verdict, failed.error) == (
            "",
            0.0,
            NO_ANSWER,
            "no microphone",
        )
        assert not failed.right
