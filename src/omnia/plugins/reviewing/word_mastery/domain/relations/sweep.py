"""Pure planning of a relation-card sweep: which cards to lock, release and hold back today.

No ``aqt``/``anki`` imports. The glue (:mod:`~omnia.plugins.reviewing.word_mastery.integration.sweeper`) reads the
collection into :class:`SweepNote`/:class:`SweepCard` snapshots, asks :class:`SweepPlanner` for
a :class:`SweepPlan`, and applies it as one undo step.

A relation card is in one of three states, recorded by a :class:`Mark` in its custom data:

* **never seen** — new, not suspended, no mark: a card just created, typically by adding a
  relation template to a note type that already has thousands of notes. The first sweep that
  meets it ADOPTS it: lock it, or (when the word is ready and the day's unlock cap allows) leave
  it active and mark it unlocked.
* **locked** — suspended by Omnia, marked ``locked``. The mark is how a sweep tells ITS
  suspension from the user's: a card the user suspended carries no mark, and nothing here ever
  unsuspends a card without one. Suspension (not a far-future due date) because it is visibly
  reversible in the Browser and changes no scheduling data.
* **released** — marked ``unlocked``: unsuspended if Omnia had suspended it, never locked again.
  Remembering the release is what lets a released-but-not-yet-studied card stay released when
  the word dips below the unlock bar for a day, and what lets the daily cap count a note once.

**Hold = Anki's manual bury**, for today only: Anki unburies at the next day rollover and the
card's schedule is untouched. Only cards that would actually be shown today are buried, so a
sweep does not rewrite (and re-sync) every relation card of every shaky word.

**Release to the front.** A relation template added to thousands of existing notes gives its
new cards positions at the END of the new-card queue, so a released card would wait behind
every other new card in the deck and never be met while the word is studied. A release
therefore also moves the card to the front (:attr:`SweepPlan.front`) — new cards only: a
studied card has no queue position. Cards released before this existed are brought forward
ONCE by a catch-up sweep (``catch_up``): every released, still-new card the user has not
suspended.
"""

from __future__ import annotations

import enum
from collections.abc import Iterable
from dataclasses import dataclass, field
from typing import Any, Optional

from omnia.plugins.reviewing.word_mastery.domain.memory import (
    CardMemory,
    MasteryPolicy,
    WordMastery,
)
from omnia.plugins.reviewing.word_mastery.domain.relations.relation_gate import (
    RelationAction,
    RelationGate,
)
from omnia.plugins.reviewing.word_mastery.domain.roles import NoteTypeRoles


class Mark(enum.Enum):
    """The value Omnia stores in a relation card's custom data."""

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
    """

    card_id: int
    template: str
    memory: CardMemory
    suspended: bool = False
    buried: bool = False
    mark: Optional[Mark] = None
    due_today: bool = False

    @property
    def available(self) -> bool:
        """Neither suspended nor buried."""
        return not (self.suspended or self.buried)

    @property
    def never_seen(self) -> bool:
        """New, unmarked and not put aside by the user — the only card a sweep may lock."""
        return self.memory.is_new and self.mark is None and self.available


@dataclass(frozen=True)
class SweepNote:
    """One note of a configured note type, with every card it has."""

    note_id: int
    roles: NoteTypeRoles
    cards: tuple[SweepCard, ...]

    def core_cards(self) -> list[SweepCard]:
        """Cards that measure the word."""
        return [card for card in self.cards if self.roles.is_core(card.template)]

    def truth_cards(self) -> list[SweepCard]:
        """Cards where recall is measured for real."""
        return [card for card in self.cards if self.roles.is_truth(card.template)]

    def relation_cards(self) -> list[SweepCard]:
        """Cards the gate decides about."""
        return [card for card in self.cards if self.roles.is_relation(card.template)]

    @property
    def released(self) -> bool:
        """A relation card was released before: studied, or marked unlocked."""
        return any(
            not card.memory.is_new or card.mark is Mark.UNLOCKED
            for card in self.relation_cards()
        )

    def word(self, policy: MasteryPolicy) -> WordMastery:
        """The note's word strength."""
        return WordMastery.of(
            policy,
            (card.memory for card in self.core_cards()),
            (card.memory for card in self.truth_cards()),
        )


@dataclass(frozen=True)
class UnlockBudget:
    """The daily cap on how many notes may have their relation cards released.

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
    """

    lock: list[int] = field(default_factory=list)
    release: list[int] = field(default_factory=list)
    clear: list[int] = field(default_factory=list)
    unsuspend: list[int] = field(default_factory=list)
    front: list[int] = field(default_factory=list)
    bury: list[int] = field(default_factory=list)
    released_notes: int = 0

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
        if card.mark is Mark.LOCKED and card.suspended:
            self.unsuspend.append(card.card_id)
        if to_front and card.memory.is_new:
            self.front.append(card.card_id)

    def add_clear(self, card: SweepCard) -> None:
        """Remove ``card``'s mark, unsuspending it if Omnia had locked it."""
        self.clear.append(card.card_id)
        if card.mark is Mark.LOCKED and card.suspended:
            self.unsuspend.append(card.card_id)


class SweepPlanner:
    """Plans a sweep from snapshots (see the module docstring for the states it uses)."""

    def __init__(
        self,
        policy: MasteryPolicy,
        gate: RelationGate,
        *,
        release_to_front: bool = False,
    ) -> None:
        """Create a planner.

        Args:
            policy: How strong a word is.
            gate: What its relation cards do about it.
            release_to_front: A released card that is still new also moves to the front of the
                new-card queue. Off by default here, so the planner writes only what it is told
                to; the plugin passes its setting (on by default).
        """
        self._policy = policy
        self._gate = gate
        self._release_to_front = release_to_front

    def plan(
        self,
        notes: Iterable[SweepNote],
        strays: Iterable[SweepCard] = (),
        *,
        unlock_budget: Optional[int] = None,
        catch_up: bool = False,
    ) -> SweepPlan:
        """Plan every note, and clear the marks no configuration covers any more.

        Args:
            notes: Notes of the configured note types.
            strays: Marked cards OUTSIDE that scope — a note type the user unticked or removed,
                or a template no longer listed as a relation. Left locked, they would stay
                suspended with nothing ever deciding to release them.
            unlock_budget: How many notes may be released by this sweep (None: no cap). The
                strongest words go first; a ready note over the cap waits, locked, for a later
                day.
            catch_up: Also move every card released EARLIER (marked unlocked), still new and
                not suspended by the user, to the front of the new-card queue — the one-off for
                cards released before releases went to the front.
        """
        plan = SweepPlan()
        decided = [(note, *self._decide(note)) for note in notes]
        granted = self._grant(decided, unlock_budget)
        plan.released_notes = len(granted)
        for note, action, _word in decided:
            waits = (
                action is RelationAction.UNLOCK
                and note.note_id not in granted
                and self._needs_release(note)
            )
            if waits:  # ready, but over today's cap: as if not ready yet
                action = RelationAction.KEEP if note.released else RelationAction.LOCK
            self._apply(note, action, plan, to_front=self._release_to_front)
            if catch_up:
                plan.front.extend(self._released_and_new(note))
        for card in strays:
            if card.mark is not None:
                plan.add_clear(card)
        return plan

    def decide(self, note: SweepNote) -> RelationAction:
        """The gate's action for ``note``, before the unlock cap."""
        return self._decide(note)[0]

    def _decide(self, note: SweepNote) -> tuple[RelationAction, WordMastery]:
        word = note.word(self._policy)
        return self._gate.decide(word, released=note.released), word

    def _grant(
        self,
        decided: list[tuple[SweepNote, RelationAction, WordMastery]],
        budget: Optional[int],
    ) -> set[int]:
        """The notes allowed to release today: strongest word first, up to ``budget``."""
        wanting = [
            (note, word)
            for note, action, word in decided
            if action is RelationAction.UNLOCK and self._needs_release(note)
        ]
        wanting.sort(
            key=lambda pair: (
                -pair[1].stability_days,
                -pair[1].retrievability,
                pair[0].note_id,
            )
        )
        if budget is not None:
            wanting = wanting[: max(0, budget)]
        return {note.note_id for note, _word in wanting}

    @staticmethod
    def _needs_release(note: SweepNote) -> bool:
        """Releasing ``note`` would change something (and so spends the cap)."""
        relations = note.relation_cards()
        if any(card.mark is Mark.LOCKED for card in relations):
            return True
        return not note.released and any(card.never_seen for card in relations)

    @staticmethod
    def _released_and_new(note: SweepNote) -> list[int]:
        """Cards released before, never studied, and not suspended by the user since.

        Disjoint from what this sweep releases: a release is of a card marked locked or of an
        unmarked one, never of one already marked unlocked.
        """
        return [
            card.card_id
            for card in note.relation_cards()
            if card.mark is Mark.UNLOCKED and card.memory.is_new and not card.suspended
        ]

    @staticmethod
    def _apply(
        note: SweepNote, action: RelationAction, plan: SweepPlan, *, to_front: bool
    ) -> None:
        released = note.released
        for card in note.relation_cards():
            if action is RelationAction.UNLOCK:
                if card.mark is Mark.LOCKED or (card.never_seen and not released):
                    plan.add_release(card, to_front=to_front)
            elif action is RelationAction.LOCK:
                # Only a never-seen card. A studied card is never locked — that would hide its
                # review history — and an unmarked suspended one is the user's.
                if card.never_seen:
                    plan.lock.append(card.card_id)
            elif (
                action is RelationAction.HOLD
                and card.available
                and card.due_today
                and card.mark is not Mark.LOCKED
            ):
                plan.bury.append(card.card_id)
