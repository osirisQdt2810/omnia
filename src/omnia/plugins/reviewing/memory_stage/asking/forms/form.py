"""The answer forms and the interface each of them implements (:class:`QuestionForm`).

Pure: no ``aqt``/``anki`` imports. A card is asked in one of three forms, easiest first:
**choice** (the answer among options), **cue** (the answer with letters hidden) and **type** (no
help). Which form a showing calls for comes from its level (its memory at Level 1, its target's
ladder at Level 2); which forms a card template allows, and what happens when the one called
for is not allowed, is :class:`~.ticks.FormTicks`'. Each form is one implementation, its own
subpackage (``choice/``, ``cue/``, ``type/``): it builds its :class:`Question` from a
:class:`FormRequest`, or says it cannot (too few options for a choice, an answer too short for a
hint), and the next allowed form is tried.
"""

from __future__ import annotations

import enum
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import TYPE_CHECKING, ClassVar, Optional

if TYPE_CHECKING:
    from omnia.plugins.reviewing.memory_stage.quiz import (
        AnswerText,
        HintMaker,
        HintStyle,
        ScopedPool,
    )


class AnswerForm(enum.Enum):
    """How the card's answer is asked (the stored values are persisted: never renamed)."""

    CHOICE = "choice"
    CUE = "cue"
    TYPE = "type"

    @property
    def rank(self) -> int:
        """How hard the form is: 0 for a choice, 2 for typing."""
        return FORM_ORDER.index(self)


#: The forms, easiest first.
FORM_ORDER = (AnswerForm.CHOICE, AnswerForm.CUE, AnswerForm.TYPE)


@dataclass(frozen=True)
class FormRequest:
    """What a form needs to ask one showing.

    Attributes:
        seed: Seeds everything random about the showing (the card and its review count).
        answer: The answer asked: Level 1's answer field, or Level 2's pinned item.
        cue_style: The card template's cue style (``random`` or a :class:`HintStyle` value).
        written: Wrong options written on the note (Level 1's choices field), in order.
        pool: Other notes' answers, for wrong options a choice still lacks (None: none).
        group: The asked note's group value (wrong options from the same group first).
        distinct: The asked note's distinct value (never a wrong option sharing it).
        excluded: Never offered as a wrong option: this note's other right answers (Level 2).
    """

    seed: str
    answer: AnswerText
    cue_style: str
    written: tuple[str, ...] = ()
    pool: Optional[ScopedPool] = None
    group: str = ""
    distinct: str = ""
    excluded: tuple[str, ...] = ()


@dataclass(frozen=True)
class Question:
    """What one form asks: the answer, and the options of a choice or the hint of a cue.

    Attributes:
        form: The form asked.
        answer: The answer.
        options: Choice only: the answer and the wrong options, in display order.
        stack: Choice only: the options are sentences, drawn one per line.
        cue: Cue only: the hint.
        hint: Cue only: the style the hint is drawn in.
    """

    form: AnswerForm
    answer: AnswerText
    options: tuple[str, ...] = ()
    stack: bool = False
    cue: str = ""
    hint: Optional[HintStyle] = None


class QuestionForm(ABC):
    """One answer form: builds its question for a showing, or says it cannot.

    Args:
        hints: Draws a cue's hint (shared, so every form agrees on a seed's style).
    """

    #: The form this implementation asks.
    form: ClassVar[AnswerForm]

    def __init__(self, hints: HintMaker) -> None:
        self._hints = hints

    @abstractmethod
    def ask(self, request: FormRequest) -> Optional[Question]:
        """The question this form asks for ``request``; None when it cannot ask it.

        None moves the showing on to the next form its card template allows.
        """
