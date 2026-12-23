"""Level 1: the card's own answer, in the form its memory calls for (:class:`LevelOne`).

Pure: no ``aqt``/``anki`` imports. The answer is the card template's answer field as plain
text (a field listing items is one answer made of them, :meth:`~....quiz.AnswerText.of_field`);
the form, the note type's thresholds on the card's stability and recall
(:class:`~...forms.FormPolicy`); wrong options for a choice come first from the template's
choices field, scoped by its group and distinct fields. A card template that names no answer
field asks nothing itself: no round.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Optional

from omnia.core.language.notes.text import strip_markup
from omnia.plugins.reviewing.memory_stage.asking.levels.level import (
    AnswerLevel,
    Round,
    RoundRequest,
)
from omnia.plugins.reviewing.memory_stage.quiz import AnswerText, ChoiceList


class LevelOne(AnswerLevel):
    """Asks the card template's answer field."""

    number = 1

    def round(self, request: RoundRequest) -> Optional[Round]:
        """The card's own answer, in the form its memory calls for; None: it asks nothing."""
        spec = request.spec
        if not spec.asks:
            return None
        fields = request.fields
        written = ChoiceList.parse(_plain(fields, spec.choices_field)) or []
        return Round(
            level=1,
            wanted=request.policy.form_for(request.memory),
            answer_field=spec.answer_field,
            answer=AnswerText.of_field(fields.get(spec.answer_field, "") or ""),
            written=tuple(written),
            group=_plain(fields, spec.group_field).strip(),
            distinct=_plain(fields, spec.distinct_field).strip(),
        )


def _plain(fields: Mapping[str, str], name: str) -> str:
    """The plain text of field ``name`` (empty when unnamed or missing)."""
    return strip_markup(fields.get(name, "") or "") if name else ""
