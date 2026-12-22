"""The type form: the answer typed (or said) with no help (:class:`TypeForm`).

Pure: no ``aqt``/``anki`` imports. Nothing is drawn but the card's one typing box, so this form
can always be asked.
"""

from __future__ import annotations

from typing import Optional

from omnia.plugins.reviewing.memory_stage.stages.forms.form import (
    AnswerForm,
    FormRequest,
    Question,
    QuestionForm,
)


class TypeForm(QuestionForm):
    """Asks the answer in the typing box alone."""

    form = AnswerForm.TYPE

    def ask(self, request: FormRequest) -> Optional[Question]:
        """Always a question: the box asks."""
        return Question(self.form, request.answer)
