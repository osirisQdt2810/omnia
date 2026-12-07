"""Card memories at a chosen point on the forgetting curve, for the domain's tests."""

from __future__ import annotations

from omnia.plugins.reviewing.word_mastery.stages.memory import (
    DEFAULT_DECAY,
    CardMemory,
    CardState,
    MasteryStage,
    Recall,
)


def card_memory(
    stability: float,
    elapsed: float,
    *,
    decay: float = DEFAULT_DECAY,
    state: CardState = CardState.REVIEW,
    lapsed: bool = False,
    last: MasteryStage | None = None,
) -> CardMemory:
    return CardMemory(
        state=state,
        recall=Recall(stability, elapsed, decay),
        lapsed_this_session=lapsed,
        last_stage=last,
    )


def elapsed_for(target_r: float, stability: float, decay: float = 0.5) -> float:
    """Days after which a card of ``stability`` reads ``target_r`` (the curve, inverted)."""
    factor = 0.9 ** (-1 / decay) - 1
    return (target_r ** (-1 / decay) - 1) * stability / factor
