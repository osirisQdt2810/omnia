"""An item's answer part picked by the learner's own class (:class:`PythonPicker`).

Pure: no ``aqt``/``anki`` imports. Wraps the learner's :class:`~..picker.AnswerPicker`, loaded
by :class:`~...user_code.loader.CodeLoader`, and holds it to what it promised: a string or None.
"""

from __future__ import annotations

from omnia.plugins.reviewing.word_mastery.extraction.answer_part.picker import (
    AnswerPicker,
)


class PythonPicker(AnswerPicker):
    """The learner's picker, its answer checked.

    Args:
        inner: An instance of the learner's class.
    """

    def __init__(self, inner: AnswerPicker) -> None:
        self._inner = inner

    def pick(self, item: str) -> str | None:
        """The learner's answer part.

        Raises:
            TypeError: The learner's ``pick`` returned something other than a string or None.
        """
        value = self._inner.pick(item)
        if value is not None and not isinstance(value, str):
            raise TypeError("pick() must return a string or None")
        return value.strip() if value and value.strip() else None
