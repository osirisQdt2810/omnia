"""The one error the exam markup raises: :class:`MarkupError`, with the line it is about.

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations


class MarkupError(ValueError):
    """A field that does not follow the exam markup, at one line counted from 1.

    In a Sheet the line is the n-th line holding text (blank lines are not counted, so a field
    broken by ``<div>`` and the same field broken by newlines give the same number). In a field
    split by ``||`` (Answers, Script, Cues) it is the part's place. ``message`` says what is
    wrong in words a content writer can act on; ``str(error)`` is ``line <n>: <message>``.
    """

    def __init__(self, line: int, message: str) -> None:
        super().__init__(f"line {line}: {message}")
        self.line = line
        self.message = message
