"""The note's Talk field: what a chat about the scene opens with (:class:`SceneTalk`). Pure.

One row: the opening question, and how an answer to it may begin::

    What do you think happened to their father? | I think he … because …

It is stored, so a chat opens at once and has something to ask where no model answers.
"""

from __future__ import annotations

from dataclasses import dataclass

from omnia.plugins.samples.sample.movie_listening.scene.fields.rows import FieldRows


@dataclass(frozen=True)
class SceneTalk:
    """The opening of a chat.

    Attributes:
        asks: The question.
        starter: How an answer may begin (``""``: no help).
    """

    asks: str
    starter: str = ""

    @property
    def field(self) -> str:
        """The Talk field."""
        parts = (self.asks, self.starter) if self.starter else (self.asks,)
        return FieldRows.write([FieldRows.join(parts)]) if self.asks else ""

    @classmethod
    def read(cls, field: str) -> SceneTalk:
        """The opening ``field`` holds; an empty one when it holds none."""
        rows = FieldRows.read(field)
        asks, *rest = FieldRows.parts(rows[0]) if rows else [""]
        return cls(asks, rest[0] if rest else "")
