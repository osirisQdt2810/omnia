"""A thread's turns in order, and what the panel shows of them: :class:`Conversation`.

A turn's title (``"Turn 3"``) is worded here, beside the turn it names; the panel's fixed words
are :data:`~omnia.plugins.samples.sample.interview_speaking.conversation_view.button.LABELS`.

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from typing import Any

from omnia.core.language.i18n import Text, tr
from omnia.core.reviewer.side import ANSWER
from omnia.plugins.samples.sample.interview_speaking.conversation_view.spec import (
    ThreadNote,
)

_TURN = Text("Turn {step}", "Lượt {step}")


@dataclass(frozen=True)
class Part:
    """One part of a turn's answer: the answer text of one content note."""

    number: int
    text: str
    note_id: int


@dataclass(frozen=True)
class Turn:
    """One question of the interviewer and the parts of the answer, in order.

    Attributes:
        step: The turn number.
        questions: The question, once — several notes of a turn share it. More than one only
            when the notes disagree.
        parts: The answer parts, by part number.
    """

    step: int
    questions: tuple[str, ...]
    parts: tuple[Part, ...]


@dataclass(frozen=True)
class Conversation:
    """A thread's turns, in order."""

    turns: tuple[Turn, ...]

    @classmethod
    def of(cls, thread: str, notes: Iterable[ThreadNote]) -> Conversation:
        """Group the content notes of ``thread`` among ``notes`` into turns.

        Numerically ordered (``2`` before ``10``, ``03`` is 3); ties keep note-id order. A note
        without a step or a part tag, or of another thread, is left out.
        """
        content = sorted(
            (n for n in notes if n.is_content and n.in_thread(thread)),
            key=lambda n: (n.step, n.part, n.note_id),
        )
        by_step: dict[int, list[ThreadNote]] = {}
        for note in content:
            by_step.setdefault(note.step or 0, []).append(note)
        return cls(
            tuple(
                Turn(
                    step=step,
                    questions=tuple(
                        dict.fromkeys(n.question for n in group if n.question)
                    ),
                    parts=tuple(
                        Part(n.part or 0, n.answer, n.note_id)
                        for n in group
                        if n.answer
                    ),
                )
                for step, group in by_step.items()
            )
        )

    def panel_turns(
        self, current: ThreadNote, side: str, *, show_later: bool
    ) -> list[dict[str, Any]]:
        """The turns the panel draws for ``current``'s card on ``side``, JSON-ready.

        Each turn carries its title in Omnia's language (``"Turn 3"``), whether it is the card's
        turn, and what of it is hidden.

        What is hidden behind "Show the rest" follows the card's place in the conversation:

        * earlier turns, and earlier parts of the current turn, are always shown;
        * the current note's answer — its part, or the whole turn for a practice variant — is
          hidden on the QUESTION side and shown on the ANSWER side;
        * later parts and later turns are hidden unless ``show_later``.

        A card without a step tag practises the whole thread: every question is shown and every
        answer counts as its own.
        """
        on_question = side != ANSWER
        turns = []
        for turn in self.turns:
            later = current.step is not None and turn.step > current.step
            is_current = turn.step == current.step
            turns.append(
                {
                    "step": turn.step,
                    "title": tr(_TURN.format(step=turn.step)),
                    "current": is_current,
                    "hidden": later and not show_later,
                    "questions": list(turn.questions),
                    "parts": [
                        {
                            "text": part.text,
                            "hidden": self._hides(
                                current, turn, part, on_question, show_later
                            ),
                        }
                        for part in turn.parts
                    ],
                }
            )
        return turns

    @staticmethod
    def _hides(
        current: ThreadNote, turn: Turn, part: Part, on_question: bool, show_later: bool
    ) -> bool:
        """Whether ``part`` of ``turn`` waits behind the toggle for ``current``'s card."""
        if current.step is not None and turn.step < current.step:
            return False
        if current.step is not None and turn.step > current.step:
            return not show_later
        # The current turn — or, for a card without a step, every turn.
        if current.step is None or current.part is None or part.number == current.part:
            return on_question
        if part.number < current.part:
            return False
        return not show_later
