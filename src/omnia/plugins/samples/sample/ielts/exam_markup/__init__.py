"""The exam markup of the IELTS Exam notes: question papers, answer keys, scripts and cues.

The Exam notes write a printed practice test field for field in one small text grammar, so a
test from a book and an original one read the same. The modules, one per field:

- ``sheet``: :class:`QuestionSheet`, a Sheet or Questions field as groups of questions, and the
  question kinds (:data:`KINDS`).
- ``answers``: :class:`AnswerKey`, an Answers field: what each question accepts, and marking.
- ``script``: :class:`Script`, a Listening Script's lines, speakers and ``[Qn]`` marks.
- ``cues``: :class:`Cues`, where each answer is heard in a real recording.
- ``errors``: :class:`MarkupError`, raised by every parser with the line it is about.

This package is the grammar's reference implementation. The Listening and Reading Exam
templates carry its JavaScript twin (``window.IELTSMarkup``), checked against the same golden
corpus as these modules. Nothing in the add-on imports it yet: the tools that check and import
IELTS notes do.

Its modules import only each other, relatively, so a plain Python with neither Anki nor the
add-on's dependencies loads it as a top-level package: put the ``ielts`` folder on ``sys.path``
and ``import exam_markup``. Imported as ``omnia.plugins...`` it runs the add-on's packages above
it, which need both.

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

from .answers import MAX_OPTIONAL, Answer, AnswerKey
from .cues import Cues
from .errors import MarkupError
from .script import Script, ScriptLine
from .sheet import (
    CHOICE_KINDS,
    GAP_KINDS,
    ITEM_KINDS,
    KINDS,
    LIST_KINDS,
    Choice,
    QuestionGroup,
    QuestionSheet,
    SheetLine,
)

__all__ = [
    "CHOICE_KINDS",
    "GAP_KINDS",
    "ITEM_KINDS",
    "KINDS",
    "LIST_KINDS",
    "MAX_OPTIONAL",
    "Answer",
    "AnswerKey",
    "Choice",
    "Cues",
    "MarkupError",
    "QuestionGroup",
    "QuestionSheet",
    "Script",
    "ScriptLine",
    "SheetLine",
]
