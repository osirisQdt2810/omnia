"""Which forms a card template allows, and which one a showing then uses (:class:`FormTicks`).

Pure: no ``aqt``/``anki`` imports. A card template ticks the forms it may be asked in
(``forms = {choice, cue, type}`` in its table; absent or unreadable, a form is ticked, so a
setup from before the ticks asks exactly as it did). A showing's level calls for one form;
when it is not ticked, the next HARDER ticked form is used, else the nearest easier one. The
same order goes on when a form cannot be built this time (a choice short of options moves to
the cue, the cue to typing). With no form ticked, Memory Stages asks nothing on the card: it
shows as its template has it.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from omnia.plugins.reviewing.memory_stage.asking.forms.form import (
    FORM_ORDER,
    AnswerForm,
)

#: The template table's key of the ticks.
FORMS_KEY = "forms"


@dataclass(frozen=True)
class FormTicks:
    """The forms one card template may be asked in."""

    choice: bool = True
    cue: bool = True
    type: bool = True

    @classmethod
    def of(cls, stored: Any) -> FormTicks:
        """Read ``{choice, cue, type}`` leniently: a missing or unreadable tick is on."""
        values = stored if isinstance(stored, Mapping) else {}

        def ticked(form: AnswerForm) -> bool:
            value = values.get(form.value)
            return value if isinstance(value, bool) else True

        return cls(*(ticked(form) for form in FORM_ORDER))

    def allows(self, form: AnswerForm) -> bool:
        """``form`` is ticked."""
        return bool(getattr(self, form.value))

    @property
    def none(self) -> bool:
        """No form is ticked: the card is left to its template."""
        return not any(self.allows(form) for form in FORM_ORDER)

    def order(self, wanted: AnswerForm) -> tuple[AnswerForm, ...]:
        """The ticked forms to try for a showing that calls for ``wanted``, in order.

        ``wanted`` itself when ticked, then the harder ticked forms (easiest of them first),
        then the easier ones (hardest of them first). Empty when none is ticked.
        """
        harder = [f for f in FORM_ORDER if f.rank > wanted.rank]
        easier = [f for f in reversed(FORM_ORDER) if f.rank < wanted.rank]
        return tuple(f for f in (wanted, *harder, *easier) if self.allows(f))

    def stored(self) -> dict[str, bool]:
        """The ticks as a stored table."""
        return {form.value: self.allows(form) for form in FORM_ORDER}
