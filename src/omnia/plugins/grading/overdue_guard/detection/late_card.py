"""How late a card is, read from Anki: the facts the overdue rule and the cap decide on.

Pure: no ``aqt``/``anki`` import (``anki_compat`` reaches Anki lazily).
"""

from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Any, Optional

from omnia.core.system import anki_compat

_MS_PER_DAY = 86_400_000
_SECS_PER_DAY = 86_400
_EASE_HARD = 2


@dataclass(frozen=True)
class LateCard:
    """A reviewed card's interval and how many days past due it is answered.

    Attributes:
        card: The Anki card (asked for Hard's interval only when that matters).
        ivl_days: The card's interval before this review, in days.
        late_days: Days PAST DUE: elapsed since the last review minus the interval
            (reviewing on time is ~0). The rule's ratio and minimum are defined against
            this, not against raw elapsed days, which would flag every on-time mature card.
    """

    card: Any
    ivl_days: float
    late_days: float

    @classmethod
    def read(cls, card: Any) -> Optional[LateCard]:
        """``card``'s timing, or None when it was never reviewed."""
        last_review_ms = anki_compat.card_last_review_ms(card)
        if last_review_ms is None:
            return None
        ivl_days = float(getattr(card, "ivl", 0))
        elapsed_days = (time.time() * 1000 - last_review_ms) / _MS_PER_DAY
        return cls(card, ivl_days, elapsed_days - ivl_days)

    def hard_days(self) -> float:
        """The interval, in days, Anki gives this card for Hard (FSRS-aware)."""
        seconds = anki_compat.next_interval_seconds(self.card, _EASE_HARD) or 0
        return seconds / _SECS_PER_DAY
