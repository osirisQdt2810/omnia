"""The cue form: the answer with some of its letters hidden (:class:`CueForm`).

Pure: no ``aqt``/``anki`` imports. The hint is drawn in the card template's cue style (or a
seeded pick of the styles that suit the answer, :class:`~....quiz.HintMaker`), from the first
accepted spelling only. An answer under three letters gets no hint: the cue cannot be asked, and
the next form is tried.
"""

from __future__ import annotations

from typing import Optional

from omnia.plugins.reviewing.memory_stage.asking.forms.form import (
    AnswerForm,
    FormRequest,
    Question,
    QuestionForm,
)


class CueForm(QuestionForm):
    """Asks the answer from a hint of its letters."""

    form = AnswerForm.CUE

    def ask(self, request: FormRequest) -> Optional[Question]:
        """The hint in the style chosen for this showing; None when the answer is too short."""
        spelling = request.answer.first_spelling
        style = self._hints.choose(request.cue_style, spelling, request.seed)
        if style is None:
            return None
        cue = self._hints.hint(style, spelling, request.seed)
        return Question(self.form, request.answer, cue=cue, hint=style)
