"""What another feature heard, judged by the card on screen."""

from __future__ import annotations

import pytest

from omnia.plugins.reviewing.voice_answer.config import VoiceAnswerSettings
from omnia.plugins.reviewing.voice_answer.listening.card_reader import CardReader
from omnia.plugins.reviewing.voice_answer.listening.lent import CardRule
from omnia.plugins.reviewing.voice_answer.matching.checker import AnswerChecker
from tests.plugins.reviewing.voice_answer.voice_fakes import FakeBridge, FakeCard

_LINE = "The boat takes two bags and you've already filled three."
#: Longer than the answers that are matched as one: its share decides.
_LONG = _LINE[:-1] + " so leave the lamp on the table and come down with me."


def _rule(card=True, **settings) -> CardRule:
    chosen = VoiceAnswerSettings(language="en", **settings)
    bridge = FakeBridge(FakeCard(fields={"Word": "robust"}))
    return CardRule(
        CardReader(chosen, bridge),
        AnswerChecker(chosen, embedder=lambda: None, llm=lambda: None),
        lambda: bridge.card if card else None,
    )


class TestTheRule:
    def test_the_line_is_right_and_another_is_not(self):
        rule = _rule()

        assert rule.says(_LINE, _LINE)
        assert not rule.says("good morning everybody", _LINE)

    @pytest.mark.parametrize(("share", "right"), [(0.5, True), (1.0, False)])
    def test_how_much_of_a_sentence_is_enough_is_the_cards(self, share, right):
        most = (
            "The boat takes two bags and you've filled three so leave the lamp and come"
        )

        assert _rule(match_coverage=share).says(most, _LONG) is right

    def test_nothing_said_or_no_card_is_not_right(self):
        assert not _rule().says(" ", _LINE)
        assert not _rule(card=False).says(_LINE, _LINE)
