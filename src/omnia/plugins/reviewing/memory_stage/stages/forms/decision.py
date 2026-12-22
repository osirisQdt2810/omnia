"""Memory Stages' form for a showing, offered to other features by name: :class:`FormDecision`.

A feature that asks a card's question itself, part by part (Interview Speaking's step-through),
claims the card (``AnswerEvents.askers``): Memory Stages then draws no panel and adds no box on
it. It still decides how strongly that card is asked, from its memory, and this is how the
other feature reads the decision without importing Memory Stages (ADR-019): published under
:data:`CAPABILITY` while Memory Stages is on, gone when it is off.

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import TYPE_CHECKING, Any, Optional

if TYPE_CHECKING:
    from omnia.plugins.reviewing.memory_stage.stages.plan import ShowPlan

#: The name the decision is published under while Memory Stages is on.
CAPABILITY = "memory_stage.forms"


class FormDecision:
    """The form a card's showing is asked in, read from Memory Stages' plan of it.

    Args:
        plan_for: The plan of a card's showing, decided once and shared (claimed or not).
    """

    def __init__(self, plan_for: Callable[[Any], Optional[ShowPlan]]) -> None:
        self._plan_for = plan_for

    def form_for(self, card: Any) -> str:
        """``"choice"``, ``"cue"`` or ``"type"``: the first form the showing tries.

        ``""`` when Memory Stages does not ask ``card`` (its note type or template is not set
        up, or no form is ticked). Never raises: a plan that cannot be made reads as none.
        """
        try:
            plan = self._plan_for(card)
        except Exception:
            return ""
        if plan is None or not plan.asks or plan.form is None:
            return ""
        return str(plan.form.value)
