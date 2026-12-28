"""What one card's round 2 listens for, read from its settings (:class:`SecondRound`).

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Any, Optional

from omnia.core.language.i18n import t
from omnia.plugins.reviewing.voice_answer.cards.second_round.fields import WHEN_RIGHT
from omnia.plugins.reviewing.voice_answer.listening.answer_side.cue import Outcome
from omnia.plugins.reviewing.voice_answer.listening.answer_side.setup import DoneSetup


@dataclass(frozen=True)
class SecondRound:
    """Round 2 of one card's back.

    Attributes:
        done: How it listens: round 1's setup with round 2's tries, "Hide" and "“done” moves on
            too", over the card's audio or not (its items are the reader's to add).
        needs_right: It follows only an item that was said, not an answer given.
    """

    done: DoneSetup
    needs_right: bool = False

    @classmethod
    def of(cls, settings: Any, first: DoneSetup) -> Optional[SecondRound]:
        """Round 2 as ``settings`` ask for it, listening as ``first`` does; None when it is off
        ("Say a word to move on" off switches it off too)."""
        if not (first.enabled and settings.done2_enabled is True):
            return None
        done = replace(
            first,
            word_too=settings.done2_word_too is not False,
            hide=settings.done2_hide_items is True,
            hide_ms=max(0, int(settings.done2_hide_seconds)) * 1000,
            tries=max(0, int(settings.done2_tries)),
            over_audio=settings.done2_over_audio is True,
        )
        return cls(done, needs_right=str(settings.done2_when) == WHEN_RIGHT)

    def follows(self, outcome: Outcome) -> bool:
        """Whether round 2 comes after ``outcome``, a take of round 1 that would move the card
        on: after an item, never after the word "done"."""
        return bool(outcome.item) and not (self.needs_right and outcome.revealed)

    @staticmethod
    def line(done: DoneSetup) -> str:
        """What a tooltip says as round 2 begins: the fields asked for, never their items."""
        return t(
            "Round 2: one more item, from {fields}",
            "Lượt 2: thêm một mục, từ {fields}",
            fields=", ".join(done.asked_fields),
        )
