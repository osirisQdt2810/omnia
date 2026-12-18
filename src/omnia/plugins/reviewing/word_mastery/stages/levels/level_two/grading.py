"""What a miss at Level 2 is graded (:class:`MissGrade`).

Pure: no ``aqt``/``anki`` imports. A card at Level 2 still knows its own answer: missing one of
its other answers says little about it, so by default a miss there is graded **Hard**, keeping
the card's memory, and never **Again**. A card template may choose **Again** instead, so a miss
at Level 2 lapses the card like a miss at Level 1. A miss is Again or Hard (as on the ladder);
Good and Easy pass untouched. Memory Stages grades nothing itself (ADR-094): this is a rule of
the ease pipeline over whatever the graders measured, or the learner's press.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from omnia.plugins.reviewing.word_mastery.stages.levels.level_two.ladder import (
    is_right,
)
from omnia.plugins.reviewing.word_mastery.stages.levels.level_two.spec import (
    MISS_AGAIN,
)

_AGAIN = 1
_HARD = 2


@dataclass(frozen=True)
class MissGrade:
    """The grade a Level-2 miss becomes.

    Attributes:
        grade: ``hard`` or ``again`` (:data:`~.spec.MISS_GRADES`).
    """

    grade: str

    @property
    def ease(self) -> int:
        """The miss grade as an ease."""
        return _AGAIN if self.grade == MISS_AGAIN else _HARD

    def apply(self, ease: int) -> Optional[int]:
        """The ease a Level-2 answer graded ``ease`` becomes; None: it stays."""
        if is_right(ease) or ease == self.ease:
            return None
        return self.ease
