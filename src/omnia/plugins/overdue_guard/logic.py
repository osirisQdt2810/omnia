"""Pure overdue-detection logic (no Anki imports — unit-testable).

A card is "overdue" when it is both sufficiently late in absolute days and late relative to
its interval. An overdue card is forced to Hard (or Again, if even the Hard interval would
push it too far out).
"""

from __future__ import annotations

from typing import Optional

from omnia.core.reviewer.ease_pipeline import EASE_NAMES, GraderStatus

EASE_AGAIN = 1
EASE_HARD = 2
EASE_GOOD = 3


class OverdueRule:
    """Decides the forced ease for an overdue card."""

    def __init__(
        self, ratio: float, min_days: int, force_again_after_days: int
    ) -> None:
        """Initialise the rule.

        Args:
            ratio: lateness / interval at/above which a card counts as overdue.
            min_days: minimum absolute days late before the rule can trigger.
            force_again_after_days: if the predicted Hard interval exceeds this many days,
                force Again instead of Hard. 0 disables this escalation.
        """
        self._ratio = ratio
        self._min_days = min_days
        self._force_again_after_days = force_again_after_days

    def is_overdue(self, ivl_days: float, late_days: float) -> bool:
        """Return whether a card with these values counts as overdue."""
        if ivl_days <= 0 or late_days < self._min_days:
            return False
        return (late_days / ivl_days) >= self._ratio

    def forced_ease(
        self,
        requested: int,
        ivl_days: float,
        late_days: float,
        hard_ivl_days: float,
    ) -> Optional[int]:
        """Return the ease an overdue card should get, or None to leave ``requested`` as-is.

        Args:
            requested: the ease decided so far (1-4).
            ivl_days: the card's current interval, in days.
            late_days: how many days late the review is.
            hard_ivl_days: the interval (days) a Hard press would schedule.
        """
        if requested == EASE_AGAIN:
            return None  # respect an explicit Again — don't upgrade it
        if not self.is_overdue(ivl_days, late_days):
            return None
        if (
            self._force_again_after_days > 0
            and hard_ivl_days > self._force_again_after_days
        ):
            return EASE_AGAIN
        return EASE_HARD

    def status(
        self,
        plugin_id: str,
        name: str,
        ivl_days: float,
        late_days: float,
        hard_ivl_days: float,
    ) -> GraderStatus:
        """What this rule will do to a card with these values, for the learner to read.

        Phrased for a Good press, the grade the rule exists to cap. A measured grade is left
        alone whatever this says (ADR-023); the display learns that from the pipeline's trace.

        Args:
            ivl_days / late_days / hard_ivl_days: As for :meth:`forced_ease`;
                ``hard_ivl_days`` is only read when the card is overdue.
        """
        forced = self.forced_ease(EASE_GOOD, ivl_days, late_days, hard_ivl_days)
        if late_days >= 1:
            lateness = (
                f"{_days(late_days)} late on a {round(ivl_days, 1):g}-day interval"
            )
        else:
            lateness = "On time" if late_days <= 0 else "Less than a day late"
        if forced is None:
            if ivl_days <= 0:
                reason = "Not on a day interval yet."
            else:
                needed = max(float(self._min_days), self._ratio * ivl_days)
                reason = f"{lateness}; it counts as overdue from {_days(needed)} late."
            return GraderStatus(
                plugin_id, name, "Overdue", "not overdue", reason, applies=False
            )
        reason = f"{lateness}: a grade nothing measured is capped to Hard"
        if forced == EASE_AGAIN:
            reason += (
                f", and Hard would still wait {_days(hard_ivl_days)} "
                f"(over {self._force_again_after_days}), so Again"
            )
        return GraderStatus(
            plugin_id,
            name,
            "Overdue",
            f"overdue → {EASE_NAMES[forced]}",
            reason + ".",
        )


def _days(value: float) -> str:
    """``"1 day"``, ``"2.4 days"``: a day count as a learner reads it."""
    shown = round(value, 1)
    return f"{shown:g} day" if shown == 1 else f"{shown:g} days"
