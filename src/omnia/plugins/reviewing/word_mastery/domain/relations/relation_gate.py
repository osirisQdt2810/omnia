"""When a word's relation cards (synonym, antonym, word family) may be studied.

Pure: no ``aqt``/``anki`` imports. The sweep (:mod:`.sweep`) plans with the gate's decisions;
:mod:`~omnia.plugins.reviewing.word_mastery.domain.memory` says how secure the word is.
"""

from __future__ import annotations

import enum
from dataclasses import dataclass
from typing import Any

from omnia.plugins.reviewing.word_mastery.domain.memory import WordMastery


class RelationAction(enum.Enum):
    """What a sweep does with one note's relation cards."""

    #: Not ready, and never released: keep locked cards locked, lock never-seen new ones.
    LOCK = "lock"
    #: Ready: release them (subject to the daily unlock cap).
    UNLOCK = "unlock"
    #: Released before and still holding: leave everything as it is.
    KEEP = "keep"
    #: Released before but shaky today: bury the relation cards due today (back tomorrow).
    HOLD = "hold"


@dataclass(frozen=True)
class RelationGate:
    """Decides when a word's relation cards may be studied.

    A relation card (synonym, antonym, word family) asks about the word's neighbours, and only
    makes sense once the word itself is secure; studied too early it is noise that competes with
    the meaning for the same memory.

    * **Unlock** needs the word (its truth card, see :class:`WordMastery`) to be settled with
      ``S >= unlock_stability_days`` and ``R >= unlock_retrievability``.
    * A note whose relation cards have never been released stays **locked** until then.
    * A released note is never locked again — its cards may hold review history the learner
      would lose sight of — but it is **held back** for the day when the word is shaky: a
      card read in (re)learning or failed this session, or ``R < hold_below`` (typically after
      a break). Otherwise it is **kept** as it is.

    The unlock bar (0.85) sitting above the hold bar (0.80) is deliberate: a word hovering
    around one number would otherwise flip between states on alternate days.
    """

    unlock_stability_days: float = 21.0
    unlock_retrievability: float = 0.85
    hold_below: float = 0.80

    @classmethod
    def from_settings(cls, settings: Any) -> RelationGate:
        """Read the thresholds off the plugin's settings model."""
        return cls(
            unlock_stability_days=settings.unlock_stability_days,
            unlock_retrievability=settings.unlock_retrievability,
            hold_below=settings.hold_below,
        )

    def is_ready(self, word: WordMastery) -> bool:
        """The word is secure enough to study its relations."""
        return (
            not word.unsettled
            and word.stability_days >= self.unlock_stability_days
            and word.retrievability >= self.unlock_retrievability
        )

    def decide(self, word: WordMastery, *, released: bool) -> RelationAction:
        """The action for one note.

        Args:
            word: The note's word strength.
            released: The note's relation cards were released before (one has been studied,
                or Omnia marked one released).
        """
        if self.is_ready(word):
            return RelationAction.UNLOCK
        if not released:
            return RelationAction.LOCK
        if word.unsettled or word.retrievability < self.hold_below:
            return RelationAction.HOLD
        return RelationAction.KEEP
