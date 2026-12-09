"""Card memories at a chosen point on the forgetting curve, for the domain's tests."""

from __future__ import annotations

from omnia.plugins.reviewing.word_mastery.stages.memory import (
    DEFAULT_DECAY,
    CardMemory,
    CardState,
    Recall,
)


def card_memory(
    stability: float,
    elapsed: float,
    *,
    decay: float = DEFAULT_DECAY,
    state: CardState = CardState.REVIEW,
    lapsed: bool = False,
) -> CardMemory:
    return CardMemory(
        state=state,
        recall=Recall(stability, elapsed, decay),
        lapsed_this_session=lapsed,
    )


def elapsed_for(target_r: float, stability: float, decay: float = 0.5) -> float:
    """Days after which a card of ``stability`` reads ``target_r`` (the curve, inverted)."""
    factor = 0.9 ** (-1 / decay) - 1
    return (target_r ** (-1 / decay) - 1) * stability / factor


def memory_at(stability: float, retrievability: float, **kwargs) -> CardMemory:
    """A reviewed card with ``stability`` that reads ``retrievability`` now (decay 0.5)."""
    return card_memory(stability, elapsed_for(retrievability, stability), **kwargs)
