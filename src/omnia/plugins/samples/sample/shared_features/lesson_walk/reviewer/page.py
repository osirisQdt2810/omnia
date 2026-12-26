"""What a lesson card's page is told: :class:`LessonPage`.

The page draws everything itself, with or without Omnia, and defines ``window.omniaLesson``. Omnia
hands it one message at a time, ``window.omniaLesson.take({type, …})``. The types and their keys
are a template contract: append-only, never renamed.

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

import json
from typing import Any, Optional

from omnia.plugins.samples.sample.shared_features.lesson_walk.marking import IdeaMark


class LessonPage:
    """Builds the statements that talk to the page."""

    @staticmethod
    def take(kind: str, **values: Any) -> str:
        """Hand the page one message (nothing when it does not listen)."""
        message = json.dumps({"type": kind, **values})
        return (
            'if (window.omniaLesson && typeof window.omniaLesson.take === "function") '
            f"{{ window.omniaLesson.take({message}); }}"
        )

    @classmethod
    def listening(cls, index: int, *, again: bool) -> str:
        """The microphone hears idea ``index``; ``again``: a wrong answer said once more."""
        return cls.take("again" if again else "listening", index=index)

    @classmethod
    def deaf(cls, index: int) -> str:
        """The microphone hears idea ``index`` no more, and nothing was answered."""
        return cls.take("deaf", index=index)

    @classmethod
    def speaking(cls, index: int) -> str:
        """The learner has begun to answer idea ``index``."""
        return cls.take("speaking", index=index)

    @classmethod
    def checking(cls, index: int) -> str:
        """The answer to idea ``index`` is over, and being written down."""
        return cls.take("checking", index=index)

    @classmethod
    def note(cls, mark: IdeaMark, exercise: str = "", line: str = "") -> str:
        """A teacher's note on an answer given before: its ticks, its grade and the note;
        ``line``: how the lesson went, once it is over."""
        named = {"exercise": exercise} if exercise else {}
        told = {"line": line} if line else {}
        return cls.take("note", **mark.payload(), **named, **told)

    @classmethod
    def mark(cls, mark: IdeaMark, exercise: str = "") -> str:
        """An idea was answered aloud: its verdict and grade; ``exercise``: whose idea it is, on
        a card with several (the page may have gone on to another)."""
        named = {"exercise": exercise} if exercise else {}
        return cls.take("mark", **mark.payload(), **named)

    @classmethod
    def expire(cls, index: Optional[int], *, listened: bool = False) -> str:
        """Idea ``index``'s time is up: submit what is in the box; ``listened``: a microphone
        heard the learner out, so an empty box is no answer. None: the time after something
        read or watched to its end is up: turn the card over."""
        return cls.take("expire", index=index, listened=listened)

    @classmethod
    def next(cls, index: int) -> str:
        """Go on from idea ``index`` (the page ignores it once another is on screen)."""
        return cls.take("next", index=index)

    @classmethod
    def tick(cls, seconds: int) -> str:
        """``seconds`` left before the idea is turned by time; 0: no timer runs."""
        return cls.take("tick", seconds=seconds)

    @classmethod
    def pause(cls, on: bool) -> str:
        """Something is read over the card (``on``), or no more: stop or resume its audio."""
        return cls.take("pause", on=on)

    @classmethod
    def enter(cls) -> str:
        """Enter was pressed outside the box: Check, or Next."""
        return cls.take("enter")
