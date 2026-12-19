"""A conversation as the panel lists it: :class:`Conversation`, its :class:`Step` and :class:`Answer`.

A step is one question of the interviewer and the model answer to it: the answer of one note
(a follow-up written as its own answered note), the parts of one long answer split over several
notes, or nothing yet (a question a note's FollowUps lists that no note answers). The sources
(``..sources``) build a conversation; the panel (:mod:`.panel`) decides what of it is shown.

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from omnia.plugins.samples.sample.interview_speaking.conversation_view.bar import (
    HiringBar,
)


@dataclass(frozen=True)
class Answer:
    """One paragraph of a step's model answer: the answer text of one note.

    Attributes:
        text: The answer as plain text.
        note_id: The note it comes from.
        part: Its part number in a split answer (``0`` for a note without a part tag).
    """

    text: str
    note_id: int
    part: int = 0


@dataclass(frozen=True)
class Step:
    """One question of the interviewer and its model answer.

    Attributes:
        questions: The question, once: several notes of a step share it. More than one only
            when the notes disagree.
        answers: The model answer's paragraphs, in order; empty: no model answer yet.
        note_ids: The notes the step lists (their progress is the step's).
        key_phrases: What a good answer to it covers, from its notes, once each.
        tag: Its step number in the thread (``thread-step::3``), or None for a question only a
            FollowUps field lists.
        mock: One of its notes is a mock interview.
        bar: The strongest hiring bar of its notes, or None.
    """

    questions: tuple[str, ...]
    answers: tuple[Answer, ...] = ()
    note_ids: tuple[int, ...] = ()
    key_phrases: tuple[str, ...] = ()
    tag: Optional[int] = None
    mock: bool = False
    bar: Optional[HiringBar] = None

    @property
    def answered(self) -> bool:
        """Some note answers it."""
        return bool(self.answers)

    @property
    def parts(self) -> tuple[int, ...]:
        """The part numbers of its split answer (empty for an answer in one note)."""
        return tuple(answer.part for answer in self.answers if answer.part)

    def holds(self, note_id: int) -> bool:
        """``note_id`` is one of its notes."""
        return note_id in self.note_ids


@dataclass(frozen=True)
class Conversation:
    """A conversation's steps, in the order they are asked."""

    steps: tuple[Step, ...] = ()

    def without(self, note_id: int) -> Conversation:
        """The conversation without the step ``note_id`` belongs to (a mock's own scenario)."""
        return Conversation(tuple(s for s in self.steps if not s.holds(note_id)))
