"""Whether what was said is an answer, by the rules of the card on screen: :class:`CardRule`.

A feature that heard an answer itself (a line measured from its recording) marks it right by the
same rule as every other answer on that card: the answer check's first tier with the card's own
settings (how a short answer is matched, "Share of a sentence to say" for a long one).

No ``aqt`` import.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import replace
from typing import Any

from omnia.plugins.reviewing.voice_answer.listening.card_reader import CardReader
from omnia.plugins.reviewing.voice_answer.matching.checker import AnswerChecker
from omnia.plugins.reviewing.voice_answer.matching.judging import CORRECT, Judgement


class CardRule:
    """Judges a transcript as the card on screen would.

    Args:
        reader: Reads the settings and the language a card uses.
        checker: The answer check.
        card: The card on screen.
    """

    def __init__(
        self, reader: CardReader, checker: AnswerChecker, card: Callable[[], Any]
    ) -> None:
        self._reader = reader
        self._checker = checker
        self._card = card

    def says(self, transcript: str, answer: str) -> bool:
        """Whether ``transcript`` is ``answer``."""
        card = self._card()
        if card is None or not transcript.strip():
            return False
        report = self._checker.using(self._reader.settings(card)).first(
            transcript,
            replace(self._reader.model_answer(card), text=answer),
            self._reader.language(card),
        )
        return report is not None and Judgement.of(report).verdict == CORRECT
