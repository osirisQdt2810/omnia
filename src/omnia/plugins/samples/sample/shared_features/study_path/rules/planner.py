"""What one sweep locks, releases and clears: :class:`UnlockPlanner` and its :class:`PathPlan`.

Pure: no ``aqt``/``anki`` import.

Per note, per gated role (practice, mock), in this order:

1. A card the learner set aside (suspended, no mark, no other Omnia hold) is never touched.
2. A card marked locked that the learner unsuspended becomes released: their choice wins, and it
   spends no budget.
3. A note whose topics are through (:class:`~.gate.PathGate`) and that still has a card to
   release (marked locked, or never seen) is a candidate. Candidates are granted in TEACHING
   ORDER, the order the deck would teach them (the role's first new card's queue position, then
   the note id), under each role's daily cap. A granted note's locked cards are released
   (unsuspended unless another component holds them), its never-seen cards marked released.
4. A note not through yet, or over today's cap, keeps what it has; its never-seen cards are
   locked (marked and suspended) unless the note was STARTED (any card answered), which never
   gains a lock unless the learner asked for that. A released card is never locked again, so a
   topic dipping below the bar does not shut notes already opened.
5. Marks on cards no longer in play (a note type switched off, a role gone, a note whose topic
   tags went away) are cleared, unsuspending what only Study Path held.

Release to the front (an option): the cards released this sweep, and those released earlier
that are still new and waiting, go to the front of the new-card queue in their current order.
Earlier releases already sit at the front, so the teaching order holds with nothing stored.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from typing import Any, Optional

from omnia.plugins.samples.sample.shared_features.study_path.rules.gate import PathGate
from omnia.plugins.samples.sample.shared_features.study_path.rules.roles import Role
from omnia.plugins.samples.sample.shared_features.study_path.rules.snapshot import (
    LOCKED,
    RELEASED,
    PathCard,
    PathSnapshot,
)
from omnia.plugins.samples.sample.shared_features.study_path.topics import TopicPath

#: The roles whose notes wait, in the order a day's caps are spent.
GATED_ROLES = (Role.PRACTICE, Role.MOCK)


@dataclass(frozen=True)
class DailyBudget:
    """How many notes of one role may open on one collection day.

    The same shape as Memory Stages' unlock budget, copied rather than shared: the two count
    different things (notes of a role here, notes of a note type there) and are stored by
    different components, so a shared class would couple two plugins' persisted formats for
    thirty lines. A cap of 0 means no limit.

    Attributes:
        cap: Notes per day (0: no limit).
        day: The collection day ``count`` belongs to.
        count: Notes opened on ``day``.
    """

    cap: int
    day: int = -1
    count: int = 0

    @classmethod
    def from_stored(cls, cap: int, stored: Any) -> DailyBudget:
        """Read the stored ``{"day", "count"}``; anything unreadable counts as a fresh day."""
        if not isinstance(stored, Mapping):
            return cls(cap)
        try:
            return cls(cap, int(stored.get("day", -1)), int(stored.get("count", 0)))
        except (TypeError, ValueError):
            return cls(cap)

    def used(self, today: int) -> int:
        """Notes opened on ``today``."""
        return self.count if self.day == today else 0

    def remaining(self, today: int) -> Optional[int]:
        """Notes that may still open on ``today``; None for no limit."""
        if self.cap <= 0:
            return None
        return max(0, self.cap - self.used(today))

    def spent(self, today: int, notes: int) -> DailyBudget:
        """The budget after ``notes`` more opened on ``today``."""
        return DailyBudget(self.cap, today, self.used(today) + notes)

    def stored(self) -> dict[str, int]:
        """The form kept in config."""
        return {"day": self.day, "count": self.count}


@dataclass
class PathPlan:
    """What one sweep will write; card ids per change.

    Attributes:
        lock: Mark locked and suspend.
        release: Mark released.
        clear: Remove the mark.
        unsuspend: Unsuspend (cards among ``release`` and ``clear`` that only we held).
        front: To the front of the new-card queue, in this order.
        released_notes: The notes opened, per role (what spends the caps and the toast says).
    """

    lock: list[int] = field(default_factory=list)
    release: list[int] = field(default_factory=list)
    clear: list[int] = field(default_factory=list)
    unsuspend: list[int] = field(default_factory=list)
    front: list[int] = field(default_factory=list)
    released_notes: dict[Role, list[int]] = field(default_factory=dict)

    @property
    def is_empty(self) -> bool:
        """Nothing to write."""
        return not (self.lock or self.release or self.clear or self.front)

    @property
    def opened(self) -> int:
        """How many notes opened, every role together."""
        return sum(len(notes) for notes in self.released_notes.values())

    def summary(self) -> str:
        """Counts only (no card content), for the one log line a sweep writes."""
        return (
            f"locked={len(self.lock)} released={len(self.release)} "
            f"cleared={len(self.clear)} unsuspended={len(self.unsuspend)} "
            f"to_front={len(self.front)} notes_opened={self.opened}"
        )

    @classmethod
    def joined(cls, plans: Iterable[PathPlan]) -> PathPlan:
        """One plan writing every one of ``plans`` (the paths', which never share a card), in
        order: one write, so one undo step."""
        joined = cls()
        for plan in plans:
            for into, ids in zip(joined._cards(), plan._cards(), strict=True):
                into.extend(ids)
            for role, notes in plan.released_notes.items():
                joined.released_notes.setdefault(role, []).extend(notes)
        return joined

    def keep_written(self, written: PathPlan) -> None:
        """Trim this plan to what ``written``, a plan it was joined into, kept once written
        (the writer drops a card it could not mark, or another component now holds)."""
        for own, kept in zip(self._cards(), written._cards(), strict=True):
            found = set(kept)
            own[:] = [cid for cid in own if cid in found]

    def _cards(self) -> tuple[list[int], ...]:
        """Its card lists, always in this order."""
        return (self.lock, self.release, self.clear, self.unsuspend, self.front)

    def add_release(self, card: PathCard) -> None:
        """Mark ``card`` released, unsuspending it when only our lock held it."""
        self.release.append(card.card_id)
        if card.ours_to_unsuspend:
            self.unsuspend.append(card.card_id)

    def add_clear(self, card: PathCard) -> None:
        """Remove ``card``'s mark, unsuspending it when only our lock held it."""
        self.clear.append(card.card_id)
        if card.ours_to_unsuspend:
            self.unsuspend.append(card.card_id)


@dataclass(frozen=True)
class _Candidate:
    """A note whose cards of one role may open now."""

    role: Role
    note_id: int
    position: float
    cards: tuple[PathCard, ...]


class UnlockPlanner:
    """Plans a sweep from a snapshot (see the module docstring for the rules it applies).

    Args:
        gate: Whether a note's topics are through.
        release_to_front: Opened cards also go to the front of the new-card queue.
        lock_started: A note already studied may gain locks too (off: it never does).
    """

    def __init__(
        self, gate: PathGate, *, release_to_front: bool, lock_started: bool
    ) -> None:
        self._gate = gate
        self._release_to_front = release_to_front
        self._lock_started = lock_started

    def plan(
        self, snapshot: PathSnapshot, budgets: Mapping[Role, Optional[int]]
    ) -> PathPlan:
        """The plan for ``snapshot``, opening at most ``budgets[role]`` notes per role.

        Args:
            snapshot: The collection as read.
            budgets: Notes each role may still open today; absent or None: no limit.
        """
        plan = PathPlan()
        candidates: list[_Candidate] = []
        waiting: list[tuple[bool, tuple[PathCard, ...]]] = []
        for cards in snapshot.notes().values():
            started = any(card.reps > 0 for card in cards)
            topics = TopicPath.leaves(cards[0].topics) if cards else frozenset()
            for card in cards:
                if (not card.role.gated or not topics) and card.mark is not None:
                    plan.add_clear(card)  # no longer in play: let it go
            if not topics:
                continue
            for role in GATED_ROLES:
                group = self._in_play(cards, role, plan)
                if not group:
                    continue
                if self._gate.verdict(topics, role).ready and self._needs_release(
                    group
                ):
                    candidates.append(
                        _Candidate(role, group[0].note_id, _position(group), group)
                    )
                else:
                    waiting.append((started, group))
        for started, group in [*self._grant(candidates, budgets, plan), *waiting]:
            self._hold(group, started, plan)
        for card in snapshot.strays:
            if card.mark is not None:
                plan.add_clear(card)
        if self._release_to_front and plan.opened:
            plan.front = self._front(snapshot, plan)
        return plan

    @staticmethod
    def _in_play(
        cards: tuple[PathCard, ...], role: Role, plan: PathPlan
    ) -> tuple[PathCard, ...]:
        """The note's cards of ``role`` Study Path may act on; a lock the learner undid is
        recorded as released on the way (their choice wins, at no budget)."""
        group = []
        for card in cards:
            if card.role is not role or card.set_aside_by_user:
                continue
            if card.mark == LOCKED and not card.suspended and not card.held_elsewhere:
                plan.release.append(card.card_id)
                continue
            group.append(card)
        return tuple(group)

    @staticmethod
    def _needs_release(group: tuple[PathCard, ...]) -> bool:
        """Opening the note would change something (and so spends the cap)."""
        return any(card.mark == LOCKED or card.never_seen for card in group)

    def _grant(
        self,
        candidates: list[_Candidate],
        budgets: Mapping[Role, Optional[int]],
        plan: PathPlan,
    ) -> list[tuple[bool, tuple[PathCard, ...]]]:
        """Open candidates in teaching order within the caps; return those left waiting."""
        left: list[tuple[bool, tuple[PathCard, ...]]] = []
        used: dict[Role, int] = {}
        for candidate in sorted(candidates, key=lambda c: (c.position, c.note_id)):
            cap = budgets.get(candidate.role)
            if cap is not None and used.get(candidate.role, 0) >= max(0, cap):
                started = any(card.reps > 0 for card in candidate.cards)
                left.append((started, candidate.cards))
                continue
            used[candidate.role] = used.get(candidate.role, 0) + 1
            plan.released_notes.setdefault(candidate.role, []).append(candidate.note_id)
            for card in candidate.cards:
                if card.mark == LOCKED or card.never_seen:
                    plan.add_release(card)
        return left

    def _hold(self, group: tuple[PathCard, ...], started: bool, plan: PathPlan) -> None:
        """Keep a waiting note's cards back: lock what was never seen (a started note only
        when the learner asked for it)."""
        if started and not self._lock_started:
            return
        for card in group:
            if card.never_seen:
                plan.lock.append(card.card_id)

    @staticmethod
    def _front(snapshot: PathSnapshot, plan: PathPlan) -> list[int]:
        """Released new cards free to study, by their current queue position."""
        released_now = set(plan.release)
        unsuspended = set(plan.unsuspend)
        queued = []
        for card in snapshot.cards:
            if not card.is_new or card.held_elsewhere:
                continue
            free = card.available or card.card_id in unsuspended
            if (card.card_id in released_now and free) or (
                card.mark == RELEASED and card.available
            ):
                queued.append(card)
        return [
            card.card_id
            for card in sorted(queued, key=lambda c: (_rank(c.position), c.card_id))
        ]


def _rank(position: Optional[int]) -> float:
    return float("inf") if position is None else float(position)


def _position(cards: Iterable[PathCard]) -> float:
    """A note's place in teaching order: its first new card's queue position."""
    return min((_rank(c.position) for c in cards if c.is_new), default=float("inf"))
