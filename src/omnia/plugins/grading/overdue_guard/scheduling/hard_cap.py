"""The cap on a late Hard's interval (pure arithmetic, no Anki imports).

Lowering an overdue card's grade to Hard used to be the whole remedy, and with FSRS it is not
enough: a recall that succeeds at low retrievability raises stability most, so Anki's Hard on a
card reviewed a month late can still schedule it further out than it was before. The cap keeps
a late Hard close to the interval the card had: at most ``factor`` times it (and, when set, at
most ``max_days``), always at least one day more, and never longer than Anki scheduled.

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

import math
from typing import Optional


class HardCap:
    """How long a late card answered Hard may wait, in whole days.

    Args:
        factor: The cap as a multiple of the interval before the review (``1.2``).
        max_days: An absolute ceiling in days; 0 for none.
    """

    def __init__(self, factor: float, max_days: int = 0) -> None:
        self._factor = factor
        self._max_days = max_days

    def limit(self, old_ivl_days: float) -> int:
        """The longest a late Hard may wait for a card whose interval was ``old_ivl_days``.

        ``old × factor`` rounded half up (``12.5`` → ``13``, as a learner rounds, not Python's
        round-half-to-even), lowered to ``max_days`` when that is set, then raised to at least
        one day more than the old interval: a Hard never brings a card back sooner than its
        last interval, which is what Again is for.
        """
        old = int(old_ivl_days)
        cap = math.floor(old * self._factor + 0.5)
        if self._max_days > 0:
            cap = min(cap, self._max_days)
        return max(cap, old + 1)

    def shortened(self, old_ivl_days: float, scheduled_days: float) -> Optional[int]:
        """The days a late Hard should wait instead of ``scheduled_days``, or None to keep it.

        None when Anki's own interval is already within the cap: the cap only shortens.

        Args:
            old_ivl_days: The card's interval before this review.
            scheduled_days: The interval Anki gives (or gave) the Hard answer.
        """
        cap = self.limit(old_ivl_days)
        return cap if scheduled_days > cap else None
