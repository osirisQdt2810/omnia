"""When a card of the chain may be studied, from how well its prerequisite card is known.

Pure: no ``aqt``/``anki`` imports. The sweep (:mod:`.sweep`) plans with the gate's decisions.
"""

from __future__ import annotations

import enum
from dataclasses import dataclass

from omnia.plugins.reviewing.word_mastery.stages.forms import FormPolicy
from omnia.plugins.reviewing.word_mastery.stages.memory import CardMemory


class UnlockAction(enum.Enum):
    """What a sweep does with one gated card."""

    #: Not ready, and never released: keep a locked card locked, lock a never-seen one.
    LOCK = "lock"
    #: Ready: release it (subject to the daily cap).
    UNLOCK = "unlock"
    #: Released before and still holding: leave it as it is.
    KEEP = "keep"
    #: Released before but shaky today: bury it if due today (back tomorrow).
    HOLD = "hold"


@dataclass(frozen=True)
class UnlockGate:
    """Decides when a gated card may be studied.

    A card that builds on another (the word's meaning before producing it, its meaning before
    its relations) only makes sense once that card is secure; studied too early it competes with
    it for the same memory.

    * **Unlock** needs the prerequisite card secure (:meth:`FormPolicy.is_secure`).
    * A card never released stays **locked** until then.
    * A released card is never locked again — it may hold review history the learner would lose
      sight of — but it is **held back** for the day when the prerequisite is shaky: in
      (re)learning, failed this session, or ``R < hold_below`` (typically after a break).
      Otherwise it is **kept** as it is.
    """

    def decide(
        self,
        prerequisite: CardMemory,
        policy: FormPolicy,
        *,
        released: bool,
        hold_below: float,
    ) -> UnlockAction:
        """The action for one gated card whose prerequisite card has ``prerequisite``."""
        if policy.is_secure(prerequisite):
            return UnlockAction.UNLOCK
        if not released:
            return UnlockAction.LOCK
        if prerequisite.unsettled or prerequisite.recall.retrievability < hold_below:
            return UnlockAction.HOLD
        return UnlockAction.KEEP
