"""How well a card is remembered NOW: its state, stability and current chance of recall.

Pure: no ``aqt``/``anki`` imports — the glue (:mod:`~omnia.plugins.reviewing.word_mastery.relations.sweeper`)
reads the collection into the value objects here, so every rule unit-tests headless. What the
memory decides is in the sibling modules: how a card is asked (:mod:`.forms`) and when a card of
the chain unlocks (:mod:`..relations`).

**Why "now", and not the interval.** A rule on ``ivl >= 4`` treats a word studied a year ago and
then abandoned exactly like a word reviewed yesterday: the interval was set by the last review
and nothing lowers it while the learner is away. The forgetting curve does. Retrievability ``R``
is the probability of recalling the card right now, and it falls with every day since the last
review, so it is the measure that notices a break.

**The curve** is FSRS-6's:

    R(t, S) = (1 + factor * t / S) ** (-decay),   factor = 0.9 ** (-1 / decay) - 1

``t`` is days since the last review and ``S`` the stability in days (the ``t`` at which
``R = 0.9``, for any decay). Anki stores the per-preset ``decay`` on each card (e.g. ``0.154``);
when it is unknown — a collection on an Anki before FSRS-6, or a card with no memory state —
:data:`DEFAULT_DECAY` ``0.5`` is used, which is exactly the FSRS-4.5 curve
(``factor = 19/81``). A collection without FSRS has no stability at all; the scheduled interval
stands in for it (an SM-2 interval is the scheduler's own estimate of "still remembered after
this long"), so the same rules apply to it, a little less precisely.
"""

from __future__ import annotations

import enum
from dataclasses import dataclass
from typing import Optional

#: The decay used when the card carries none: the FSRS-4.5 forgetting curve.
DEFAULT_DECAY = 0.5


class CardState(enum.IntEnum):
    """Anki's ``card.type``."""

    NEW = 0
    LEARNING = 1
    REVIEW = 2
    RELEARNING = 3


@dataclass(frozen=True)
class Recall:
    """A card's memory, reduced to what the forgetting curve needs.

    Attributes:
        stability_days: FSRS stability ``S`` — or the scheduled interval when there is none.
            ``0`` for a card that has never been studied.
        elapsed_days: Days since the last review (``t``); never negative.
        decay: The curve's decay, positive as Anki stores it.
    """

    stability_days: float
    elapsed_days: float
    decay: float = DEFAULT_DECAY

    @classmethod
    def of(
        cls,
        *,
        stability_days: Optional[float],
        ivl_days: float,
        elapsed_days: Optional[float],
        decay: Optional[float],
    ) -> Recall:
        """Build a recall from what a card carries, filling the gaps the module docstring names.

        Args:
            stability_days: FSRS stability, or None when the card has no memory state (FSRS off,
                or never reviewed under it) — the interval then stands in.
            ivl_days: The scheduled interval (``card.ivl``).
            elapsed_days: Days since the last review, or None when unknown — read as ``0``, so a
                card the glue could not date counts as just reviewed rather than forgotten.
            decay: The card's decay, or None/zero for :data:`DEFAULT_DECAY`. A negative value
                (how the FSRS papers write it) is taken by magnitude.
        """
        stability = stability_days if stability_days is not None else ivl_days
        return cls(
            stability_days=max(0.0, float(stability or 0.0)),
            elapsed_days=max(0.0, float(elapsed_days or 0.0)),
            decay=abs(float(decay)) if decay else DEFAULT_DECAY,
        )

    @property
    def retrievability(self) -> float:
        """The probability of recalling the card now (0-1); ``0`` when nothing was learned."""
        if self.stability_days <= 0:
            return 0.0
        decay = self.decay if self.decay > 0 else DEFAULT_DECAY
        factor = 0.9 ** (-1.0 / decay) - 1.0
        return float((1.0 + factor * self.elapsed_days / self.stability_days) ** -decay)


@dataclass(frozen=True)
class CardMemory:
    """One card's memory plus the scheduling facts that override it.

    Attributes:
        state: The card's :class:`CardState` (``card.type``).
        recall: Its stability / elapsed time / decay.
        lapsed_this_session: The card was answered Again since Omnia started this session. Its
            memory state may already have recovered on paper (a long-stability card keeps a
            fair stability after one lapse), but the learner just failed it.
    """

    state: CardState
    recall: Recall
    lapsed_this_session: bool = False

    @property
    def is_new(self) -> bool:
        """Never studied."""
        return self.state is CardState.NEW

    @property
    def unsettled(self) -> bool:
        """In (re)learning, or failed this session — whatever its numbers say, it is shaky."""
        return self.lapsed_this_session or self.state in (
            CardState.LEARNING,
            CardState.RELEARNING,
        )
