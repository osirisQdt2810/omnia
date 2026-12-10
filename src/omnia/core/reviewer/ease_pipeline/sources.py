"""Where a grade came from: :class:`GradeSource` (ADR-094).

A measured grade says what it measured (``MeasuredEase.source``, :mod:`.fold`), and a grader
declares what it can measure when it registers. A rule of thumb that weighs a measured grade
(Overdue Guard) reads the source, never the grader's id, so it can trust typed answers and not
clicks without knowing which feature graded either. A grade nothing measured is the learner's
press (or Auto Flip's): :attr:`GradeSource.BUTTON`.

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

from enum import Enum

from omnia.core.language.i18n import Text


class GradeSource(str, Enum):
    """What kind of answer a grade was read off.

    The values are stored (a rule's per-note-type ticks name them) and must never change.
    """

    #: Text typed into the card's typing box (by hand, or speech typed into it).
    TYPED = "typed"
    #: An option picked, or a template's own quiz: a share of items answered right.
    CHOICE = "choice"
    #: An answer said aloud and measured as speech.
    SPOKEN = "spoken"
    #: Nothing measured: a button pressed, by the learner or for them.
    BUTTON = "button"

    @property
    def label(self) -> Text:
        """The source as the learner reads it: ``"a typed answer"``."""
        return _LABELS[self]


_LABELS = {
    GradeSource.TYPED: Text("a typed answer", "câu trả lời gõ"),
    GradeSource.CHOICE: Text("a choice or quiz", "một lựa chọn hoặc bài kiểm tra"),
    GradeSource.SPOKEN: Text("a spoken answer", "câu trả lời nói"),
    GradeSource.BUTTON: Text("your press", "nút bạn nhấn"),
}
