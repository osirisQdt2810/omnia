"""How a card is asked on this showing, worked out from its own S and R (ADR-091).

Pure: no ``aqt``/``anki`` imports. Nothing here is stored: every showing works the form out
again from the card's memory, so a break lowers it and a good review raises it by itself.

* **choice** — the card is new, (re)learning, failed this session, or its chance of recall is
  below ``choice_below``: four options to pick from.
* **type** — the memory has lasted (``S >= type_stability_days``) and still holds
  (``R >= type_retrievability``): the answer is typed (or said) with no hint.
* **cue** — everything in between: a hint, in the card template's cue style.

A card that asks for no answer (a self-asking template) has no form. Any card at the type level
(a self-asking one by the same test) may swap (ADR-093): with the template's ``swap_share``, its
front asks from one of its ``front_swaps`` and, drawn apart, its back plays one of its
``back_audio_swaps``, each pair picked at random among those whose target this note fills.
"""

from __future__ import annotations

import enum
import hashlib
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace
from typing import TYPE_CHECKING, Any, Optional

from omnia.core.language.notes.field_kind import FieldKind
from omnia.core.language.notes.text import strip_markup
from omnia.plugins.reviewing.word_mastery.quiz import HintMaker, HintStyle
from omnia.plugins.reviewing.word_mastery.stages.memory import CardMemory

if TYPE_CHECKING:
    # Annotation only: the template spec reads this module's FormPolicy.
    from omnia.plugins.reviewing.word_mastery.stages.template_spec import (
        SwapPair,
        TemplateSpec,
    )

_MAX_DAYS = 36_500.0


class AnswerForm(enum.Enum):
    """How the card's answer is asked."""

    CHOICE = "choice"
    CUE = "cue"
    TYPE = "type"


def _value(entry: Mapping[str, Any], key: str, default: float, top: float) -> float:
    """A stored threshold clamped to ``0..top``; the default when it is not a number."""
    value = entry.get(key)
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return default
    return max(0.0, min(top, float(value)))


@dataclass(frozen=True)
class FormPolicy:
    """The thresholds one note type's cards share (see the module docstring).

    ``secure`` is when a card's next card in the chain unlocks.
    """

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
        """The form of a card with ``memory``."""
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


@dataclass(frozen=True)
class ShowPlan:
    """What one showing of a card does, decided once and shared by every part of it.

    Attributes:
        card_id: The card.
        reps: Its review count before this showing.
        spec: Its card template's setup.
        form: How its answer is asked; None for a self-asking card.
        front_swap: The pair the front asks from this time; None: as written.
        back_swap: The pair the back plays this time; None: as written.
        hint: The cue style of a cue showing; None otherwise, or when the answer is too short.
    """

    card_id: int
    reps: int
    spec: TemplateSpec
    form: Optional[AnswerForm]
    front_swap: Optional[SwapPair] = None
    back_swap: Optional[SwapPair] = None
    hint: Optional[HintStyle] = None

    @property
    def seed(self) -> str:
        """Seeds everything random about this showing: the same card, the same review."""
        return f"{self.card_id}:{self.reps}"


class ShowPlanner:
    """Decides a card's :class:`ShowPlan` from its memory and its note's fields."""

    def __init__(self, policy: FormPolicy, hints: HintMaker) -> None:
        self._policy = policy
        self._hints = hints

    def plan(
        self,
        *,
        card_id: int,
        reps: int,
        spec: TemplateSpec,
        memory: CardMemory,
        fields: Mapping[str, str],
    ) -> ShowPlan:
        """The plan for one showing.

        Args:
            fields: The note's fields as stored, by name.
        """
        form = self._policy.form_for(memory)
        seed = f"{card_id}:{reps}"
        front = back = None
        if form is AnswerForm.TYPE:
            front = _pick(spec.front_swaps, spec.swap_share, fields, f"{seed}\x1ffront")
            back = _pick(
                spec.back_audio_swaps, spec.swap_share, fields, f"{seed}\x1fback"
            )
        plan = ShowPlan(card_id, reps, spec, None, front, back)
        if not spec.asks:
            return plan
        if form is AnswerForm.CUE:
            answer = strip_markup(fields.get(spec.answer_field, "") or "")
            style = self._hints.choose(spec.cue_style, answer, seed)
            return replace(plan, form=form, hint=style)
        return replace(plan, form=form)


def _pick(
    pairs: Sequence[SwapPair], share: float, fields: Mapping[str, str], salt: str
) -> Optional[SwapPair]:
    """One of ``pairs`` this note fills the target of, ``share`` of the time; else None.

    Both draws depend only on ``salt`` (the card, its review count, the side): the same review,
    the same swap, on every part of the showing.
    """
    filled = [p for p in pairs if FieldKind.of(fields.get(p.target, "") or "")]
    if not filled or _fraction(f"{salt}\x1fshare") >= share:
        return None
    return filled[int(_fraction(f"{salt}\x1fpick") * len(filled))]


def _fraction(seed: str) -> float:
    """A number in ``[0, 1)`` that depends only on ``seed``."""
    digest = hashlib.sha1(seed.encode()).hexdigest()[:12]
    return int(digest, 16) / float(16**12)
