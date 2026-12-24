"""The today strip's numbers: the streak of study days, and what opened today.

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field

from omnia.plugins.samples.sample.shared_features.study_path.rules import Role


@dataclass(frozen=True)
class ReviewStreak:
    """Consecutive collection days with an answer on the path's cards.

    Attributes:
        days: The streak's length.
        active_today: Today already counts (otherwise it still runs from yesterday).
    """

    days: int
    active_today: bool

    @classmethod
    def of(cls, review_days: Iterable[int], today: int) -> ReviewStreak:
        """The streak ending today, or yesterday when today has no answer yet."""
        # ponytail: no forgiven day as Cultivation's streak has -- move cultivation's
        # scoring/streak into core if the two streaks should agree.
        days = set(review_days)
        active = today in days
        day = today if active else today - 1
        length = 0
        while day in days:
            length += 1
            day -= 1
        return cls(length, active)


@dataclass(frozen=True)
class TodaySummary:
    """What the today strip shows.

    Attributes:
        reviews: Answers on the path's cards today.
        streak: The streak.
        unlocked: Per gated role: ``(opened today, today's cap)``; a cap of 0 is no limit.
    """

    reviews: int
    streak: ReviewStreak
    unlocked: Mapping[Role, tuple[int, int]] = field(default_factory=dict)

    def payload(self) -> dict[str, object]:
        """The strip's JSON."""
        return {
            "reviews": self.reviews,
            "streak": {"days": self.streak.days, "active": self.streak.active_today},
            "unlocked": {
                role.value: [count, cap] for role, (count, cap) in self.unlocked.items()
            },
        }
