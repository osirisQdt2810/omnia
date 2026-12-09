"""How a card is asked on this showing, worked out from its own S and R (ADR-091).

Pure: no ``aqt``/``anki`` imports. Nothing here is stored: every showing works the form out
again from the card's memory, so a break lowers it and a good review raises it by itself.

* **choice** — the card is new, (re)learning, failed this session, or its chance of recall is
  below ``choice_below``: four options to pick from.
* **type** — the memory has lasted (``S >= type_stability_days``) and still holds
  (``R >= type_retrievability``): the answer is typed (or said) with no hint; now and then from
  another field (the swap).
* **cue** — everything in between: a hint, in the card template's cue style.

A card that asks for no answer (a self-asking template) has no form; its back can still play
other audio as it gets stronger (:class:`Strength`).
"""

from __future__ import annotations

import enum
import hashlib
from collections.abc import Mapping
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Optional

from omnia.core.language.notes.text import strip_markup
from omnia.plugins.reviewing.word_mastery.quiz import HintMaker, HintStyle
from omnia.plugins.reviewing.word_mastery.stages.memory import CardMemory

if TYPE_CHECKING:
    # Annotation only: the template spec reads this module's FormPolicy.
    from omnia.plugins.reviewing.word_mastery.stages.template_spec import TemplateSpec

_MAX_DAYS = 36_500.0


class AnswerForm(enum.Enum):
    """How the card's answer is asked."""

    CHOICE = "choice"
    CUE = "cue"
    TYPE = "type"


class Strength(enum.IntEnum):
    """How well the card is known, for its back audio: the slot it plays."""

    WEAK = 0
    MID = 1
    STRONG = 2


def _value(entry: Mapping[str, Any], key: str, default: float, top: float) -> float:
    """A stored threshold clamped to ``0..top``; the default when it is not a number."""
    value = entry.get(key)
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return default
    return max(0.0, min(top, float(value)))


@dataclass(frozen=True)
class FormPolicy:
    """The thresholds one note type's cards share (see the module docstring).

    ``secure`` is both when a card's next card in the chain unlocks and when its back plays the
    strong audio; ``audio_mid`` is when it plays the middle one.
    """

    choice_below: float = 0.70
    type_stability_days: float = 7.0
    type_retrievability: float = 0.85
    secure_stability_days: float = 21.0
    secure_retrievability: float = 0.85
    audio_mid_stability_days: float = 4.0
    audio_mid_retrievability: float = 0.80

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
            audio_mid_stability_days=_value(
                entry, "audio_mid_stability_days", d.audio_mid_stability_days, _MAX_DAYS
            ),
            audio_mid_retrievability=_value(
                entry, "audio_mid_retrievability", d.audio_mid_retrievability, 1.0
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
        """The card is known well enough to unlock the next card (and play strong audio)."""
        recall = memory.recall
        return (
            not memory.is_new
            and not memory.unsettled
            and recall.stability_days >= self.secure_stability_days
            and recall.retrievability >= self.secure_retrievability
        )

    def strength_for(self, memory: CardMemory) -> Strength:
        """Weak, middle or strong, for the back audio."""
        if self.is_secure(memory):
            return Strength.STRONG
        recall = memory.recall
        if (
            not memory.is_new
            and not memory.unsettled
            and recall.stability_days >= self.audio_mid_stability_days
            and recall.retrievability >= self.audio_mid_retrievability
        ):
            return Strength.MID
        return Strength.WEAK


@dataclass(frozen=True)
class ShowPlan:
    """What one showing of a card does, decided once and shared by every part of it.

    Attributes:
        card_id: The card.
        reps: Its review count before this showing.
        spec: Its card template's setup.
        form: How its answer is asked; None for a self-asking card.
        strength: How well it is known (its back audio's slot).
        swap: The type form asks from the spec's other field this time.
        hint: The cue style of a cue showing; None otherwise, or when the answer is too short.
    """

    card_id: int
    reps: int
    spec: TemplateSpec
    form: Optional[AnswerForm]
    strength: Strength
    swap: bool = False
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
        strength = self._policy.strength_for(memory)
        if not spec.asks:
            return ShowPlan(card_id, reps, spec, None, strength)
        form = self._policy.form_for(memory)
        plan = ShowPlan(card_id, reps, spec, form, strength)
        if form is AnswerForm.TYPE:
            filled = strip_markup(fields.get(spec.swap_to, "") or "").strip()
            hit = _fraction(plan.seed) < spec.swap_share
            return ShowPlan(
                card_id,
                reps,
                spec,
                form,
                strength,
                swap=spec.swaps and bool(filled) and hit,
            )
        if form is AnswerForm.CUE:
            answer = strip_markup(fields.get(spec.answer_field, "") or "")
            style = self._hints.choose(spec.cue_style, answer, plan.seed)
            return ShowPlan(card_id, reps, spec, form, strength, hint=style)
        return plan


def _fraction(seed: str) -> float:
    """A number in ``[0, 1)`` that depends only on ``seed``: the same review, the same swap."""
    digest = hashlib.sha1(f"{seed}\x1fswap".encode()).hexdigest()[:12]
    return int(digest, 16) / float(16**12)
