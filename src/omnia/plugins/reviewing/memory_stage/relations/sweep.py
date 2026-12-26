"""Pure planning of a sweep of the unlock chains: which cards to lock, release and hold back today.

Pure: no ``aqt``/``anki`` imports. The glue (:mod:`~omnia.plugins.reviewing.memory_stage.relations.sweeper`) reads the
collection into :class:`SweepNote`/:class:`SweepCard` snapshots, asks :class:`SweepPlanner` for
a :class:`SweepPlan`, and applies it as one undo step.

A gated card (one whose template ``unlocks_after`` another, :class:`~.chain.UnlockChain`) is in
one of three states, recorded by a :class:`Mark` in its custom data:

* **never seen** — new, not suspended, no mark: a card just created, typically by adding a
  template to a note type that already has thousands of notes. The first sweep that meets it
  ADOPTS it: lock it, or (when its prerequisite card is secure and the day's unlock cap allows)
  leave it active and mark it unlocked.
* **locked** — suspended by Omnia, marked ``locked``. The mark is how a sweep tells ITS
  suspension from the user's: a card the user suspended carries no mark, and nothing here ever
  unsuspends a card without one. Suspension (not a far-future due date) because it is visibly
  reversible in the Browser and changes no scheduling data.
* **released** — marked ``unlocked``: unsuspended if Omnia had suspended it, never locked again.
  Remembering the release is what lets a released-but-not-yet-studied card stay released when
  its prerequisite dips below the unlock bar for a day.

**Put aside by the learner.** Of a series, a card the learner has suspended is not waited for: it
never becomes secure, and the others say enough. Of the rest every one still has to be secure.
With all of them suspended, as with a single prerequisite, the card stays as it was: a learner who
puts a whole note aside does not ask for its last card.

A card whose note has no card of its prerequisite template (a template conditional on a field
the note leaves empty) is not gated at all: it is open, and a mark left on it is cleared.

**Held elsewhere** (ADR-107): another Omnia component may hold a card suspended too (Study Path
keeps a whole note back until its topics are learned), declared through
:class:`~omnia.core.components.services.CardHolds`. Such a card counts as never seen while it
has no mark of ours, so it is adopted (marked; the suspend changes nothing), and it is never
unsuspended here while the other still holds it: a release or a clear only changes our mark.

The daily cap counts NOTES, per note type: a note releasing two cards on one day spends one.

**Hold = Anki's manual bury**, for today only: Anki unburies at the next day rollover and the
card's schedule is untouched. Only cards that would actually be shown today are buried, so a
sweep does not rewrite (and re-sync) every gated card of every shaky note.

**Release to the front.** A template added to thousands of existing notes gives its
new cards positions at the END of the new-card queue, so a released card would wait behind
every other new card in the deck and never be met while the word is studied. A release
therefore also moves the card to the front (:attr:`SweepPlan.front`) — new cards only: a
studied card has no queue position. Cards released before this existed are brought forward
ONCE by a catch-up sweep (``catch_up``): every released, still-new card the user has not
suspended.
"""

from __future__ import annotations

import enum
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from typing import Any, Optional

from omnia.plugins.reviewing.memory_stage.asking.forms import FormPolicy
from omnia.plugins.reviewing.memory_stage.asking.recall import CardMemory
from omnia.plugins.reviewing.memory_stage.relations.chain import UnlockChain
from omnia.plugins.reviewing.memory_stage.relations.gate import (
    UnlockAction,
    UnlockGate,
)


class Mark(enum.Enum):
    """The value Omnia stores in a gated card's custom data."""

    LOCKED = "locked"
    UNLOCKED = "unlocked"

    @classmethod
    def read(cls, value: Any) -> Optional[Mark]:
        """The mark ``value`` names, or None for no (or a foreign) value."""
        try:
            return cls(value)
        except ValueError:
            return None


@dataclass(frozen=True)
class SweepCard:
    """One card as a sweep sees it.

    Attributes:
        card_id: The card id.
        template: Its card template's name.
        memory: Its memory and scheduling state.
        suspended: ``queue == -1``.
        buried: Buried by the scheduler or the user.
        mark: Omnia's mark, if it carries one.
        due_today: Would be shown in today's queue (new, learning, or a review due today).
        held_elsewhere: Another Omnia component holds it suspended (its declared mark).
    """

    card_id: int
    template: str
    memory: CardMemory
    suspended: bool = False
    buried: bool = False
    mark: Optional[Mark] = None
    due_today: bool = False
    held_elsewhere: bool = False

    @property
    def available(self) -> bool:
        """Neither suspended nor buried."""
        return not (self.suspended or self.buried)

    @property
    def never_seen(self) -> bool:
        """New, unmarked and not put aside by the user — the only card a sweep may lock.

        Suspended by another Omnia component (and by nothing of ours) still counts: that
        suspension is not the user's, so the card is adopted.
        """
        return (
            self.memory.is_new
            and self.mark is None
            and (self.available or self.held_elsewhere)
        )

    @property
    def put_aside(self) -> bool:
        """Suspended by the learner (or as a leech), by nothing of Omnia's."""
        return (
            self.suspended and self.mark is not Mark.LOCKED and not self.held_elsewhere
        )

    @property
    def ours_to_unsuspend(self) -> bool:
        """Suspended by our lock alone: releasing or clearing it unsuspends it."""
        return self.mark is Mark.LOCKED and self.suspended and not self.held_elsewhere

    @property
    def released(self) -> bool:
        """Released before: studied, or marked unlocked."""
        return not self.memory.is_new or self.mark is Mark.UNLOCKED


@dataclass(frozen=True)
class SweepNote:
    """One note of a configured note type, with every card it has.

    Attributes:
        note_id: The note.
        chain: Its note type's unlock chain.
        cards: Every card of the note.
        note_type: Its note type (whose daily cap a release spends).
        policy: Its note type's thresholds (when a prerequisite is secure).
    """

    note_id: int
    chain: UnlockChain
    cards: tuple[SweepCard, ...]
    note_type: str = ""
    policy: FormPolicy = field(default_factory=FormPolicy)

    def gated(self) -> list[tuple[SweepCard, tuple[SweepCard, ...]]]:
        """Each card whose template waits for another, with the note's cards it waits for (one,
        or those of a series the learner has not put aside).

        None of them for a card whose note has no card of that template: it is open.
        """
        return [
            (card, self._waited_for(card))
            for card in self.cards
            if self.chain.prerequisite(card.template) is not None
        ]

    def _waited_for(self, card: SweepCard) -> tuple[SweepCard, ...]:
        by_template = {other.template: other for other in self.cards}
        named = tuple(
            by_template[name]
            for name in self.chain.waits_for(card.template, by_template)
        )
        return tuple(other for other in named if not other.put_aside) or named


@dataclass(frozen=True)
class UnlockBudget:
    """The daily cap on how many notes of one note type may have a card released.

    Counted per collection day (``col.sched.today``, the same number on every synced device)
    and stored in the plugin's own config, so the count survives a restart and follows the
    collection. A cap of ``0`` releases nothing.

    Attributes:
        cap: Notes per day.
        day: The collection day ``count`` belongs to.
        count: Notes released on ``day``.
    """

    cap: int
    day: int = -1
    count: int = 0

    @classmethod
    def from_stored(cls, cap: int, stored: Any) -> UnlockBudget:
        """Read the stored ``{"day", "count"}``; anything unreadable counts as a fresh day."""
        if not isinstance(stored, dict):
            return cls(cap)
        try:
            return cls(cap, int(stored.get("day", -1)), int(stored.get("count", 0)))
        except (TypeError, ValueError):
            return cls(cap)

    def remaining(self, today: int) -> int:
        """Notes that may still be released on ``today``."""
        used = self.count if self.day == today else 0
        return max(0, self.cap - used)

    def spent(self, today: int, notes: int) -> UnlockBudget:
        """The budget after releasing ``notes`` more on ``today``."""
        used = self.count if self.day == today else 0
        return UnlockBudget(self.cap, today, used + notes)

    def stored(self) -> dict[str, int]:
        """The form kept in config."""
        return {"day": self.day, "count": self.count}


@dataclass
class SweepPlan:
    """What one sweep will change; card ids per operation.

    Attributes:
        lock: Suspend and mark locked.
        release: Mark unlocked.
        clear: Remove the mark (a card no configuration covers any more).
        unsuspend: Unsuspend — Omnia-locked cards among ``release`` and ``clear``.
        front: Move to the front of the new-card queue, in this order — released cards still
            new.
        bury: Bury for today.
        released_notes: Notes that spent the daily unlock budget.
        released_by_type: The same, per note type.
    """

    lock: list[int] = field(default_factory=list)
    release: list[int] = field(default_factory=list)
    clear: list[int] = field(default_factory=list)
    unsuspend: list[int] = field(default_factory=list)
    front: list[int] = field(default_factory=list)
    bury: list[int] = field(default_factory=list)
    released_notes: int = 0
    released_by_type: dict[str, int] = field(default_factory=dict)

    @property
    def is_empty(self) -> bool:
        """Nothing to write."""
        return not (self.lock or self.release or self.clear or self.front or self.bury)

    def summary(self) -> str:
        """Counts only — no card content — for the one log line a sweep writes."""
        return (
            f"locked={len(self.lock)} released={len(self.release)} "
            f"cleared={len(self.clear)} unsuspended={len(self.unsuspend)} "
            f"to_front={len(self.front)} held={len(self.bury)} "
            f"notes_released={self.released_notes}"
        )

    def add_release(self, card: SweepCard, *, to_front: bool = False) -> None:
        """Mark ``card`` unlocked, unsuspending it if Omnia had locked it.

        Args:
            card: The card to release.
            to_front: Also move it to the front of the new-card queue, when it is still new.
        """
        self.release.append(card.card_id)
        if card.ours_to_unsuspend:
            self.unsuspend.append(card.card_id)
        if to_front and card.memory.is_new and not card.held_elsewhere:
            self.front.append(card.card_id)

    def add_clear(self, card: SweepCard) -> None:
        """Remove ``card``'s mark, unsuspending it if Omnia had locked it."""
        self.clear.append(card.card_id)
        if card.ours_to_unsuspend:
            self.unsuspend.append(card.card_id)


class SweepPlanner:
    """Plans a sweep from snapshots (see the module docstring for the states it uses)."""

    def __init__(
        self,
        gate: UnlockGate,
        *,
        hold_below: float = 0.80,
        release_to_front: bool = False,
    ) -> None:
        """Create a planner.

        Args:
            gate: What a gated card does about its prerequisite.
            hold_below: A released card is held back for the day while its prerequisite's
                chance of recall is below this.
            release_to_front: A released card that is still new also moves to the front of the
                new-card queue. Off by default here, so the planner writes only what it is told
                to; the plugin passes its setting (on by default).
        """
        self._gate = gate
        self._hold_below = hold_below
        self._release_to_front = release_to_front

    def plan(
        self,
        notes: Iterable[SweepNote],
        strays: Iterable[SweepCard] = (),
        *,
        budgets: Optional[Mapping[str, Optional[int]]] = None,
        catch_up: bool = False,
    ) -> SweepPlan:
        """Plan every note, and clear the marks no configuration covers any more.

        Args:
            notes: Notes of the configured note types that have a chain.
            strays: Marked cards OUTSIDE that scope — a note type the user unticked or removed,
                or a template that no longer waits for another. Left locked, they would stay
                suspended with nothing ever deciding to release them.
            budgets: Per note type, how many notes may be released by this sweep (absent or
                None: no cap). The strongest prerequisites go first; a ready card over the cap
                waits, locked, for a later day.
            catch_up: Also move every card released EARLIER (marked unlocked), still new and
                not suspended by the user, to the front of the new-card queue — the one-off for
                cards released before releases went to the front.
        """
        plan = SweepPlan()
        decided = [
            (note, card, waits_for, self._decide(note, card, waits_for))
            for note in notes
            for card, waits_for in note.gated()
        ]
        granted = self._grant(decided, budgets or {})
        plan.released_notes = len(granted)
        plan.released_by_type = _count_by_type(granted)
        for note, card, waits_for, action in decided:
            if not waits_for:
                if card.mark is not None:
                    plan.add_clear(card)
                continue
            if (
                action is UnlockAction.UNLOCK
                and self._needs_release(card)
                and (note.note_type, note.note_id) not in granted
            ):
                # Ready, but over today's cap: as if not ready yet.
                action = UnlockAction.KEEP if card.released else UnlockAction.LOCK
            self._apply(card, action, plan, to_front=self._release_to_front)
            if catch_up and self._released_and_new(card):
                plan.front.append(card.card_id)
        for card in strays:
            if card.mark is not None:
                plan.add_clear(card)
        return plan

    def _decide(
        self, note: SweepNote, card: SweepCard, waits_for: tuple[SweepCard, ...]
    ) -> UnlockAction:
        if not waits_for:
            return UnlockAction.KEEP
        return self._gate.decide_all(
            [each.memory for each in waits_for],
            note.policy,
            released=card.released,
            hold_below=self._hold_below,
        )

    def _grant(
        self,
        decided: list[tuple[SweepNote, SweepCard, tuple[SweepCard, ...], UnlockAction]],
        budgets: Mapping[str, Optional[int]],
    ) -> set[tuple[str, int]]:
        """``(note type, note)`` allowed to release today: strongest prerequisite first."""
        strongest: dict[tuple[str, int], tuple[float, float]] = {}
        for note, card, waits_for, action in decided:
            if (
                not waits_for
                or action is not UnlockAction.UNLOCK
                or not self._needs_release(card)
            ):
                continue
            key = (note.note_type, note.note_id)
            strength = min(
                (each.memory.recall.stability_days, each.memory.recall.retrievability)
                for each in waits_for
            )
            strongest[key] = max(strongest.get(key, strength), strength)
        ordered = sorted(
            strongest, key=lambda k: (-strongest[k][0], -strongest[k][1], k[1])
        )
        granted: set[tuple[str, int]] = set()
        used: dict[str, int] = {}
        for note_type, note_id in ordered:
            cap = budgets.get(note_type)
            if cap is not None and used.get(note_type, 0) >= max(0, cap):
                continue
            used[note_type] = used.get(note_type, 0) + 1
            granted.add((note_type, note_id))
        return granted

    @staticmethod
    def _needs_release(card: SweepCard) -> bool:
        """Releasing ``card`` would change something (and so spends the cap)."""
        return card.mark is Mark.LOCKED or (card.never_seen and not card.released)

    @staticmethod
    def _released_and_new(card: SweepCard) -> bool:
        """Released before, never studied, and not suspended by the user since.

        Disjoint from what this sweep releases: a release is of a card marked locked or of an
        unmarked one, never of one already marked unlocked.
        """
        return card.mark is Mark.UNLOCKED and card.memory.is_new and not card.suspended

    @staticmethod
    def _apply(
        card: SweepCard, action: UnlockAction, plan: SweepPlan, *, to_front: bool
    ) -> None:
        if action is UnlockAction.UNLOCK:
            if card.mark is Mark.LOCKED or (card.never_seen and not card.released):
                plan.add_release(card, to_front=to_front)
        elif action is UnlockAction.LOCK:
            # Only a never-seen card. A studied card is never locked — that would hide its
            # review history — and an unmarked suspended one is the user's.
            if card.never_seen:
                plan.lock.append(card.card_id)
        elif (
            action is UnlockAction.HOLD
            and card.available
            and card.due_today
            and card.mark is not Mark.LOCKED
        ):
            plan.bury.append(card.card_id)


def _count_by_type(granted: Iterable[tuple[str, int]]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for note_type, _note_id in granted:
        counts[note_type] = counts.get(note_type, 0) + 1
    return counts
