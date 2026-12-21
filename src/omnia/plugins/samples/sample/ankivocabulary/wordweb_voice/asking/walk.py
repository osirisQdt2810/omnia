"""One showing's walk through the wordweb blanks: :class:`BlankWalk` (pure).

The blanks are asked in order, one spoken answer each; a wrong one goes straight on to the next.
Once every blank has an outcome the walk is finished, and the card's score is the MEAN of the
blanks' own spoken scores. Turned over before the end, the walk closes: a blank not answered
scores 0, as nothing was recalled. A turn that could not listen (no microphone) stops the walk
with its reason, and it grades nothing.

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Optional

from omnia.core.reviewer.spoken_answer import NO_ANSWER, SpokenOutcome
from omnia.plugins.samples.sample.ankivocabulary.wordweb_voice.asking.blank import (
    Blank,
)

#: What a blank not reached counts as when the walk closes early.
_NOT_REACHED = SpokenOutcome("", 0.0, NO_ANSWER)


class BlankWalk:
    """The blanks of one showing (``card_id``, ``reps``) and what each came to.

    Args:
        card_id: The card shown.
        reps: Its review count at that showing (a card shown again starts a new walk).
    """

    def __init__(self, card_id: int, reps: int) -> None:
        self.card_id = card_id
        self.reps = reps
        self._blanks: tuple[Blank, ...] = ()
        self._outcomes: dict[str, SpokenOutcome] = {}
        self._started = False
        self._closed = False
        self.error = ""

    @property
    def showing(self) -> tuple[int, int]:
        """The showing the walk belongs to."""
        return self.card_id, self.reps

    @property
    def started(self) -> bool:
        """Whether the page has said the blanks."""
        return self._started

    @property
    def blanks(self) -> tuple[Blank, ...]:
        """The blanks, in the order they are asked."""
        return self._blanks

    def start(self, blanks: Sequence[Blank]) -> bool:
        """Take the page's blanks (once); whether this started the walk."""
        if self._started or self._closed:
            return False
        self._started = True
        self._blanks = tuple(blanks)
        return True

    def next_blank(self) -> Optional[Blank]:
        """The blank to ask now, or None (all answered, closed, or failed)."""
        if self._closed or self.error:
            return None
        return next((b for b in self._blanks if b.kind not in self._outcomes), None)

    def record(self, blank: Blank, outcome: SpokenOutcome) -> bool:
        """Keep ``blank``'s outcome; a failed turn stops the walk. Whether it was kept."""
        if self._closed or blank.kind in self._outcomes or blank not in self._blanks:
            return False
        if outcome.error:
            self.error = outcome.error
            return True
        self._outcomes[blank.kind] = outcome
        return True

    def close(self) -> None:
        """The card was turned over: a blank not answered scores 0 (unless it failed)."""
        if self._closed:
            return
        self._closed = True
        if self.error:
            return
        for blank in self._blanks:
            self._outcomes.setdefault(blank.kind, _NOT_REACHED)

    @property
    def open(self) -> bool:
        """Whether blanks are still to be asked."""
        return self.next_blank() is not None

    @property
    def finished(self) -> bool:
        """Whether every blank has an outcome (and none failed): the walk can be graded."""
        return (
            self._started
            and not self.error
            and bool(self._blanks)
            and all(b.kind in self._outcomes for b in self._blanks)
        )

    def outcome_of(self, blank: Blank) -> Optional[SpokenOutcome]:
        """What ``blank`` came to, or None while it waits."""
        return self._outcomes.get(blank.kind)

    def mean(self) -> Optional[float]:
        """The mean of the blanks' spoken scores, once finished; else None."""
        if not self.finished:
            return None
        scores = [self._outcomes[b.kind].score for b in self._blanks]
        return sum(scores) / len(scores)

    def line(self) -> str:
        """``"≈ 100% · ≠ 0% · ⟲ 90%"``: each blank answered so far, by its sign."""
        return " · ".join(
            f"{blank.sign} {round(outcome.score * 100)}%"
            for blank in self._blanks
            if (outcome := self._outcomes.get(blank.kind)) is not None
        )
