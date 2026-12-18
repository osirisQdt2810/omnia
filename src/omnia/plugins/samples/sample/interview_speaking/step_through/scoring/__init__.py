"""How a stepped answer is scored: each part's score, and the card's from them.

- ``part``: :class:`PartScore`, one part answered (said, typed, picked, skipped) and its mark.
- ``card``: :class:`CardScore`, the parts' scores weighted by their words, its grade and words.
- ``typed``: :class:`TypedRatio`, a typed part's share of characters right.
- ``recall``: :class:`WordRecall`, a spoken part with no key phrase: its words said.

Pure: no ``aqt``/``anki`` imports.
"""

from omnia.plugins.samples.sample.interview_speaking.step_through.scoring.card import (
    BANDS,
    CardScore,
    badge,
)
from omnia.plugins.samples.sample.interview_speaking.step_through.scoring.part import (
    CHOICE,
    KINDS,
    MARKS,
    SAID,
    SELF,
    SKIPPED,
    TYPED,
    PartScore,
)
from omnia.plugins.samples.sample.interview_speaking.step_through.scoring.recall import (
    WordRecall,
)
from omnia.plugins.samples.sample.interview_speaking.step_through.scoring.typed import (
    TypedRatio,
)

__all__ = [
    "BANDS",
    "CHOICE",
    "KINDS",
    "MARKS",
    "SAID",
    "SELF",
    "SKIPPED",
    "TYPED",
    "CardScore",
    "PartScore",
    "TypedRatio",
    "WordRecall",
    "badge",
]
