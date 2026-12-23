"""Asks a showing in the first of its forms that can be asked (:class:`FormAsker`).

Pure: no ``aqt``/``anki`` imports. Holds one implementation of each form and walks the order a
showing's :class:`~.ticks.FormTicks` gave it: the first form that builds a question is the one
asked.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Optional

from omnia.plugins.reviewing.memory_stage.asking.forms.choice import ChoiceForm
from omnia.plugins.reviewing.memory_stage.asking.forms.cue import CueForm
from omnia.plugins.reviewing.memory_stage.asking.forms.form import (
    AnswerForm,
    FormRequest,
    Question,
    QuestionForm,
)
from omnia.plugins.reviewing.memory_stage.asking.forms.type import TypeForm
from omnia.plugins.reviewing.memory_stage.quiz import HintMaker


class FormAsker:
    """Every form, and the first of a showing's forms that can be asked.

    Args:
        hints: Draws cue hints (one maker, so every part of a showing agrees on its style).
    """

    def __init__(self, hints: Optional[HintMaker] = None) -> None:
        hints = hints or HintMaker()
        forms: tuple[QuestionForm, ...] = (
            ChoiceForm(hints),
            CueForm(hints),
            TypeForm(hints),
        )
        self._forms = {form.form: form for form in forms}

    def form(self, kind: AnswerForm) -> QuestionForm:
        """The implementation of ``kind``."""
        return self._forms[kind]

    def ask(
        self, order: Sequence[AnswerForm], request: FormRequest
    ) -> Optional[Question]:
        """The question of the first form in ``order`` that can be asked; None: none can."""
        for kind in order:
            question = self._forms[kind].ask(request)
            if question is not None:
                return question
        return None
