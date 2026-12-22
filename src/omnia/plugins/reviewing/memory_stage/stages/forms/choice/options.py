"""The choice form: the answer among wrong options (:class:`ChoiceForm`).

Pure: no ``aqt``/``anki`` imports. Wrong options come from the note first (Level 1's choices
field, seeded), then from the other notes' answers (:class:`~....quiz.ScopedPool`: the same group
first, never the same distinct value), never one of the note's own right answers (Level 2's
other items). With fewer than three, the choice cannot be asked: the next form is tried.
"""

from __future__ import annotations

from typing import Optional

from omnia.core.language.notes.text import normalize
from omnia.plugins.reviewing.memory_stage.quiz import (
    DISTRACTOR_COUNT,
    ChoiceList,
    is_sentence,
    seeded_order,
)
from omnia.plugins.reviewing.memory_stage.stages.forms.form import (
    AnswerForm,
    FormRequest,
    Question,
    QuestionForm,
)


class ChoiceForm(QuestionForm):
    """Asks the answer among three wrong options."""

    form = AnswerForm.CHOICE

    def ask(self, request: FormRequest) -> Optional[Question]:
        """Four options in a seeded order; None with fewer than three wrong ones."""
        answer = request.answer
        wrong = self.wrong_options(request)
        if len(wrong) < DISTRACTOR_COUNT:
            return None
        options = seeded_order([answer.shown, *wrong], f"{request.seed}:order")
        return Question(
            self.form,
            answer,
            options=tuple(options),
            stack=any(is_sentence(option) for option in options),
        )

    @staticmethod
    def wrong_options(request: FormRequest) -> list[str]:
        """Written options first (seeded), topped up from the pool, never an excluded one."""
        answer = request.answer
        kept_out = {normalize(text) for text in request.excluded}
        written = [
            option
            for option in ChoiceList.without_answer(request.written, answer)
            if normalize(option) not in kept_out
        ]
        chosen = seeded_order(written, request.seed)[:DISTRACTOR_COUNT]
        missing = DISTRACTOR_COUNT - len(chosen)
        if missing and request.pool is not None:
            chosen += request.pool.pick(
                answer,
                request.seed,
                count=missing,
                exclude=[*chosen, *request.excluded],
                group=request.group,
                distinct=request.distinct,
            )
        return chosen
