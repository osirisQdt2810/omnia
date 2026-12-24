"""The hiring bar a question is written to, read from its note's tags: :class:`HiringBar`.

An interview question is tagged with the bar its model answer meets: ``bar::hire`` (what a hire
says) or ``bar::strong-hire`` (what sets a strong hire apart: deeper trade-offs, failure modes,
numbers). The card templates show it as a chip from ``{{Tags}}`` (Omnia not needed); Conversation
View shows it on each step. A deeper tag (``bar::hire::draft``) counts as its level; a note with
both levels reads as the stronger one.

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from typing import Any, Optional

from omnia.core.language.i18n import Text, tr

BAR_PREFIX = "bar::"
HIRE = "hire"
STRONG_HIRE = "strong-hire"
#: The levels, weakest first: the stronger wins when a note or a step has both.
LEVELS = (HIRE, STRONG_HIRE)

_LABELS = {
    HIRE: Text("Hire bar", "Mức Hire"),
    STRONG_HIRE: Text("Strong-hire bar", "Mức Strong hire"),
}


@dataclass(frozen=True)
class HiringBar:
    """One of :data:`LEVELS`.

    Attributes:
        level: :data:`HIRE` or :data:`STRONG_HIRE`.
    """

    level: str

    @classmethod
    def of_tags(cls, tags: Iterable[str]) -> Optional[HiringBar]:
        """The strongest bar ``tags`` carry, without case as Anki compares tags; else None."""
        found = []
        for tag in tags:
            folded = tag.casefold()
            if not folded.startswith(BAR_PREFIX):
                continue
            level = folded[len(BAR_PREFIX) :].split("::", 1)[0]
            if level in LEVELS:
                found.append(cls(level))
        return cls.strongest(found)

    @classmethod
    def strongest(cls, bars: Iterable[Optional[HiringBar]]) -> Optional[HiringBar]:
        """The strongest of ``bars`` (None entries skipped), or None when there is none."""
        known = [bar for bar in bars if bar is not None]
        return max(known, key=lambda bar: LEVELS.index(bar.level)) if known else None

    def payload(self) -> dict[str, Any]:
        """What the panel draws: the level (its colour) and its label, in Omnia's language."""
        return {"level": self.level, "label": tr(_LABELS[self.level])}
