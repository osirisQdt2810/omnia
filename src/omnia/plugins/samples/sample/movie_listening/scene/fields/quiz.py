"""The note's Quiz field: the questions about a scene (:class:`QuizRows`). Pure.

One row a question, first the start of the line that holds its answer::

    0:04.6 | Why does he keep the lamp? | It was his father's. | wrong | wrong | wrong | why

The right answer stands first there and never on the card, which shuffles the four by the note's
ID. The learner may correct any part in the editor.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from typing import ClassVar, Optional

from omnia.plugins.samples.sample.movie_listening.scene.fields.rows import FieldRows


@dataclass(frozen=True)
class SceneQuestion:
    """One question about a scene.

    Attributes:
        at: The start of the line that holds the answer, as the Lines field writes it.
        asks: The question.
        right: The right answer.
        wrong: Three wrong ones.
        why: Why the right one is right, in a sentence or two.
    """

    at: str
    asks: str
    right: str
    wrong: tuple[str, str, str]
    why: str = ""

    @property
    def sound(self) -> bool:
        """Whether it can be asked: every answer says something, and no two say the same."""
        answers = [" ".join(a.lower().split()) for a in (self.right, *self.wrong)]
        return bool(self.at and self.asks and all(answers)) and len(
            set(answers)
        ) == len(answers)


class QuizRows:
    """Writes and reads the field."""

    #: The parts a row needs: the line, the question and four answers.
    _LEAST: ClassVar[int] = 6

    @staticmethod
    def write(questions: Iterable[SceneQuestion]) -> str:
        """The field for ``questions``, in the order they are asked."""
        return FieldRows.write(
            FieldRows.join((q.at, q.asks, q.right, *q.wrong, q.why)) for q in questions
        )

    @classmethod
    def read(cls, field: str) -> list[SceneQuestion]:
        """The questions that can be asked; a row the learner broke is left out."""
        found = (cls._question(FieldRows.parts(row)) for row in FieldRows.read(field))
        return [question for question in found if question is not None]

    @classmethod
    def _question(cls, parts: list[str]) -> Optional[SceneQuestion]:
        if len(parts) < cls._LEAST:
            return None
        at, asks, right, first, second, third, *why = parts
        question = SceneQuestion(
            at, asks, right, (first, second, third), " ".join(why).strip()
        )
        return question if question.sound else None
