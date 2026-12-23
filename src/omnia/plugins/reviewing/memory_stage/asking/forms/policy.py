"""The thresholds one note type's cards share (:class:`FormPolicy`, ADR-091).

Pure: no ``aqt``/``anki`` imports. Nothing here is stored per card: every showing works the
form out again from the card's memory, so a break lowers it and a good review raises it by
itself.

* **choice** — the card is new, (re)learning, failed this session, or its chance of recall is
  below ``choice_below``;
* **type** — the memory has lasted (``S >= type_stability_days``) and still holds
  (``R >= type_retrievability``);
* **cue** — everything in between.

``secure`` (``unlock_*``) is when a card's next card in the unlock chain opens.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from omnia.plugins.reviewing.memory_stage.asking.forms.form import AnswerForm
from omnia.plugins.reviewing.memory_stage.asking.recall import CardMemory

_MAX_DAYS = 36_500.0


def _value(entry: Mapping[str, Any], key: str, default: float, top: float) -> float:
    """A stored threshold clamped to ``0..top``; the default when it is not a number."""
    value = entry.get(key)
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return default
    return max(0.0, min(top, float(value)))


@dataclass(frozen=True)
class FormPolicy:
    """The thresholds one note type's cards share (see the module docstring)."""

    choice_below: float = 0.70
    type_stability_days: float = 7.0
    type_retrievability: float = 0.85
    secure_stability_days: float = 21.0
    secure_retrievability: float = 0.85

    @classmethod
    def of(cls, entry: Mapping[str, Any]) -> FormPolicy:
        """Read a note-type entry's thresholds; each unreadable one is its default.

        Clamped, never refused (ADR-024): the values sync between devices.
        """
        d = cls()
        return cls(
            choice_below=_value(entry, "choice_below", d.choice_below, 1.0),
            type_stability_days=_value(
                entry, "type_stability_days", d.type_stability_days, _MAX_DAYS
            ),
            type_retrievability=_value(
                entry, "type_retrievability", d.type_retrievability, 1.0
            ),
            secure_stability_days=_value(
                entry, "unlock_stability_days", d.secure_stability_days, _MAX_DAYS
            ),
            secure_retrievability=_value(
                entry, "unlock_retrievability", d.secure_retrievability, 1.0
            ),
        )

    def form_for(self, memory: CardMemory) -> AnswerForm:
        """The form a card with ``memory`` calls for."""
        if memory.is_new or memory.unsettled:
            return AnswerForm.CHOICE
        recall = memory.recall
        retrievability = recall.retrievability
        if retrievability < self.choice_below:
            return AnswerForm.CHOICE
        if (
            recall.stability_days >= self.type_stability_days
            and retrievability >= self.type_retrievability
        ):
            return AnswerForm.TYPE
        return AnswerForm.CUE

    def is_secure(self, memory: CardMemory) -> bool:
        """The card is known well enough to unlock the next card."""
        recall = memory.recall
        return (
            not memory.is_new
            and not memory.unsettled
            and recall.stability_days >= self.secure_stability_days
            and recall.retrievability >= self.secure_retrievability
        )
