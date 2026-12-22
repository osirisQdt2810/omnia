"""What one showing of a card does, decided once (:class:`ShowPlan`, :class:`ShowPlanner`).

Pure: no ``aqt``/``anki`` imports. Every showing works its plan out again from the card's
memory (and, at Level 2, its targets' ladders), so a break lowers it and good reviews raise it
by themselves:

1. **the level** — Level 2 when the card is strong and its note holds one of its template's
   targets (:class:`~.levels.LevelTwo`), else Level 1 (:class:`~.levels.LevelOne`); either
   makes the showing's :class:`~.levels.Round`: what it asks, and the form it calls for;
2. **the forms** — that form if the card template ticks it, then the harder ticked forms, then
   the easier ones (:class:`~.forms.FormTicks`); no form ticked asks nothing;
3. **the swaps** — once the memory reaches the template's swap thresholds (by default Level 1's
   type level: the note type's Type thresholds, whatever the ticks), with the template's
   ``swap_share``, the front asks from one of its ``front_swaps`` and, drawn apart, the back
   shows one of its ``back_swaps`` (ADR-093), each group picked at random among those whose
   pair's target this note fills; a group swaps its linked pairs with it. A Level-2 round swaps nothing.

Level 1 and Level 2 each have their own ticks (:meth:`~.template_spec.TemplateSpec.ticks`).
"""

from __future__ import annotations

import hashlib
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any, Optional

from omnia.core.language.notes.field_kind import FieldKind
from omnia.plugins.reviewing.memory_stage.quiz import HintMaker, HintStyle
from omnia.plugins.reviewing.memory_stage.stages.forms import (
    AnswerForm,
    FormPolicy,
)
from omnia.plugins.reviewing.memory_stage.stages.levels import (
    AnswerLevel,
    LevelOne,
    LevelTwo,
    Round,
    RoundRequest,
)
from omnia.plugins.reviewing.memory_stage.stages.memory import CardMemory

if TYPE_CHECKING:
    from omnia.core.language.notes.items import ItemReader
    from omnia.plugins.reviewing.memory_stage.stages.template_spec import (
        SwapPair,
        TemplateSpec,
    )


@dataclass(frozen=True)
class ShowPlan:
    """What one showing of a card does, decided once and shared by every part of it.

    Attributes:
        card_id: The card.
        reps: Its review count before this showing.
        spec: Its card template's setup.
        form: The first form tried; None when nothing is asked (a self-asking card, or no form
            ticked).
        front_swap: The pair the front asks from this time; None: as written.
        back_swap: The pair the back plays this time; None: as written.
        hint: The cue style of a showing tried first as a cue; None otherwise, or when its
            answer is too short.
        forms: Every form to try, in order (the first that can be asked is asked).
        round: What the showing asks, at its level; None when it asks nothing.
    """

    card_id: int
    reps: int
    spec: TemplateSpec
    form: Optional[AnswerForm]
    front_swap: Optional[SwapPair] = None
    back_swap: Optional[SwapPair] = None
    hint: Optional[HintStyle] = None
    forms: tuple[AnswerForm, ...] = ()
    round: Optional[Round] = field(default=None)

    @property
    def seed(self) -> str:
        """Seeds everything random about this showing: the same card, the same review."""
        return f"{self.card_id}:{self.reps}"

    @property
    def asks(self) -> bool:
        """The showing asks for an answer (a typing box, and a panel when its form draws one)."""
        return self.round is not None and bool(self.forms)

    @property
    def level(self) -> int:
        """The showing's level (1 for one asking nothing)."""
        return self.round.level if self.round is not None else 1

    @property
    def answer_field(self) -> str:
        """The field the showing's typing box compares with (``""``: no box)."""
        return self.round.answer_field if self.asks and self.round else ""


class ShowPlanner:
    """Decides a card's :class:`ShowPlan` from its memory, its note's fields and its ladders.

    Args:
        policy: The note type's thresholds.
        hints: Draws cue hints.
        reader: Reads Level-2 targets' items (None: an :class:`~omnia.core.language.notes.items.ItemReader` of
            its own, with no Python rules).
        levels: The levels, tried in order (injected in tests; by default Level 2, then 1).
    """

    def __init__(
        self,
        policy: FormPolicy,
        hints: HintMaker,
        reader: Optional[ItemReader] = None,
        levels: Optional[Sequence[AnswerLevel]] = None,
    ) -> None:
        self._policy = policy
        self._hints = hints
        if levels is None:
            level_one = LevelOne()
            levels = (LevelTwo(reader, level_one), level_one)
        self._levels = tuple(levels)

    def plan(
        self,
        *,
        card_id: int,
        reps: int,
        spec: TemplateSpec,
        memory: CardMemory,
        fields: Mapping[str, str],
        custom_data: Optional[Mapping[str, Any]] = None,
    ) -> ShowPlan:
        """The plan for one showing.

        Args:
            fields: The note's fields as stored, by name.
            custom_data: The card's custom data (its Level-2 ladders).
        """
        request = RoundRequest(
            card_id, reps, spec, memory, fields, self._policy, custom_data or {}
        )
        round_ = next(
            (r for r in (lv.round(request) for lv in self._levels) if r is not None),
            None,
        )
        seed = request.seed
        front = back = None
        if self._swaps_now(spec, memory) and (round_ is None or round_.level == 1):
            front = _pick(spec.front_swaps, spec.swap_share, fields, f"{seed}\x1ffront")
            back = _pick(spec.back_swaps, spec.swap_share, fields, f"{seed}\x1fback")
        forms = (
            spec.ticks(round_.level).order(round_.wanted) if round_ is not None else ()
        )
        first = forms[0] if forms else None
        hint = None
        if first is AnswerForm.CUE and round_ is not None:
            spelling = round_.answer.first_spelling
            hint = self._hints.choose(spec.cue_style, spelling, seed)
        return ShowPlan(
            card_id,
            reps,
            spec,
            first,
            front,
            back,
            hint,
            forms,
            round_ if forms else None,
        )

    def _swaps_now(self, spec: TemplateSpec, memory: CardMemory) -> bool:
        """The memory reaches the template's swap thresholds (by default, the type level)."""
        if spec.swap_by_type:
            return self._policy.form_for(memory) is AnswerForm.TYPE
        if memory.is_new or memory.unsettled:
            return False
        return (
            memory.recall.stability_days >= spec.swap_stability_days
            and memory.recall.retrievability >= spec.swap_retrievability
        )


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
