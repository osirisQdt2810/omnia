"""Anki glue for Memory Stages: read cards into the pure value objects, sweep, apply.

Everything here runs against a live collection, but imports Anki only through
:mod:`omnia.core.system.anki_compat`, so the module itself imports headless and the tests drive it with
fake cards and a fake collection.

* :class:`CardReader` — one Anki card → :class:`~..stages.memory.CardMemory` / :class:`~.sweep.SweepCard`.
  Shared by the sweep and the template payload, so both read memory the same way.
* :class:`CollectionSweeper` — one sweep: snapshot → :class:`~.sweep.SweepPlanner` → one undo
  step. Runs INSIDE a ``CollectionOp`` (the collection thread).
* :class:`SweepRunner` — when sweeps run: one at a time, later requests coalesced.

Omnia keeps one short key in a card's custom data (ADR-026; the backend caps a key at 8 bytes
and the whole object at 100, which a v3 custom-scheduling script shares): :data:`MARK_KEY` on
gated cards (see :class:`~.sweep.Mark`). :data:`STAGE_KEY`, the stage a card showed before
ADR-091, is no longer written; switching the feature off still clears it. Both start ``omw``
(Omnia word mastery, the feature's first name; stored in cards, so kept) so they cannot be
mistaken for, or collide with, another tool's keys.

The lock mark is declared as a card hold (:data:`HOLD`, ADR-107) while the plugin runs, and the
other components' holds are read with every card: a card another one holds is never unsuspended
here, checked again on the freshly loaded card right before the write (two sweeps of two
components may interleave on the collection thread).
"""

from __future__ import annotations

import logging
import time
from collections.abc import Callable, Iterable, Mapping
from typing import Any, Optional

from omnia.core.components.logs import get_logger
from omnia.core.components.services import CardHolds, HoldMark
from omnia.core.system import anki_compat
from omnia.plugins.reviewing.memory_stage.relations.chain import UnlockChain
from omnia.plugins.reviewing.memory_stage.relations.sweep import (
    Mark,
    SweepCard,
    SweepNote,
    SweepPlan,
    SweepPlanner,
    UnlockBudget,
)
from omnia.plugins.reviewing.memory_stage.stages.memory import (
    CardMemory,
    CardState,
    Recall,
)
from omnia.plugins.reviewing.memory_stage.stages.template_spec import NoteTypeSetup

logger = get_logger()

#: Custom-data key of a relation card's :class:`~.sweep.Mark`.
MARK_KEY = "omwl"
#: Custom-data key of the stage a card showed before ADR-091: never written, cleared on switch-off.
STAGE_KEY = "omws"
#: The one undo step a full sweep's writes are merged into.
UNDO_LABEL = "Omnia: Memory Stages"
#: The plugin's id: the owner of its card holds.
OWNER = "memory_stage"
#: Memory Stages' card hold: the lock mark, declared while the plugin runs.
HOLD = HoldMark(OWNER, MARK_KEY, Mark.LOCKED.value)


def card_mark(card: Any) -> Optional[Mark]:
    """Omnia's mark on ``card``, if any."""
    return Mark.read(anki_compat.card_custom_data(card).get(MARK_KEY))


class CardReader:
    """Reads Anki cards into value objects, for one collection at one moment."""

    def __init__(
        self,
        col: Any,
        *,
        lapsed: frozenset[int] = frozenset(),
        use_fsrs: bool = True,
        now_secs: Optional[float] = None,
        holds: Optional[CardHolds] = None,
    ) -> None:
        """Create a reader.

        Args:
            col: The collection (for today's day number when a card has no review timestamp).
            lapsed: Ids of cards answered Again this session.
            use_fsrs: Trust the cards' memory states. False when FSRS is off, where they are
                stale: the interval then stands in for stability.
            now_secs: The moment to measure from (epoch seconds); now by default.
            holds: The card holds declared (the ones declared now by default).
        """
        self._col = col
        self._lapsed = lapsed
        self._use_fsrs = use_fsrs
        self._now = time.time() if now_secs is None else now_secs
        self._holds = CardHolds.now() if holds is None else holds

    @classmethod
    def for_collection(
        cls, col: Any, lapsed: frozenset[int] = frozenset()
    ) -> CardReader:
        """A reader that trusts memory states exactly when the collection uses FSRS."""
        return cls(col, lapsed=lapsed, use_fsrs=anki_compat.fsrs_enabled(col))

    def memory(self, card: Any) -> CardMemory:
        """``card``'s memory and state."""
        stability = anki_compat.card_stability_days(card) if self._use_fsrs else None
        recall = Recall.of(
            stability_days=stability,
            ivl_days=float(getattr(card, "ivl", 0) or 0),
            elapsed_days=anki_compat.card_elapsed_days(card, self._col, self._now),
            decay=anki_compat.card_decay(card) if self._use_fsrs else None,
        )
        return CardMemory(
            state=_state(card),
            recall=recall,
            lapsed_this_session=int(card.id) in self._lapsed,
        )

    def sweep_card(self, card: Any) -> SweepCard:
        """``card`` as a sweep sees it."""
        return SweepCard(
            card_id=int(card.id),
            template=anki_compat.card_template_name(card),
            memory=self.memory(card),
            suspended=anki_compat.card_is_suspended(card),
            buried=anki_compat.card_is_buried(card),
            mark=card_mark(card),
            due_today=anki_compat.card_due_today(card, self._col),
            held_elsewhere=self._holds.held_by_others(
                anki_compat.card_custom_data(card), OWNER
            ),
        )


class CollectionSweeper:
    """One sweep over the collection, run inside a ``CollectionOp``.

    After :meth:`run` returns, :attr:`plan` holds what was planned, :attr:`budgets` what the
    daily unlock budgets became, and :attr:`caught_up` whether the one-off catch-up ran (both
    for the plugin to persist).
    """

    def __init__(
        self,
        setups: Mapping[str, NoteTypeSetup],
        planner: SweepPlanner,
        *,
        lapsed: frozenset[int] = frozenset(),
        budgets: Optional[Mapping[str, UnlockBudget]] = None,
        catch_up: bool = False,
    ) -> None:
        """Create a sweeper.

        Args:
            setups: Enabled note types' setups, by note type name.
            planner: Decides the plan.
            lapsed: Ids of cards answered Again this session.
            budgets: Per note type, its daily unlock cap and today's count so far; a note type
                absent here is not capped.
            catch_up: Bring every earlier-released, still-new card to the front of the new-card
                queue, if this is a FULL sweep (see ``catch_up`` of
                :meth:`~.sweep.SweepPlanner.plan`). A per-note sweep ignores it: it sees one
                note, and the catch-up is for the whole collection.
        """
        self._setups = dict(setups)
        self._chains = {
            name: UnlockChain.of(setup.templates)
            for name, setup in self._setups.items()
        }
        self._planner = planner
        self._lapsed = lapsed
        self._catch_up = catch_up
        self.budgets: dict[str, UnlockBudget] = dict(budgets or {})
        self.plan = SweepPlan()
        self.caught_up = False

    def run(
        self,
        col: Any,
        note_ids: Optional[Iterable[int]] = None,
        join_step: Optional[int] = None,
    ) -> Any:
        """Plan and apply a sweep; return the ``OpChanges``.

        Args:
            col: The collection.
            note_ids: Sweep only these notes, just answered. None sweeps every configured note
                type AND clears stray marks — the full sweep run on profile open and after a
                sync.
            join_step: The undo step of the answer that caused this sweep: the writes join it,
                so one Ctrl+Z takes back the answer and what it caused — as long as it is still
                on top of the undo stack. None (or a step no longer on top): a named step of its
                own.
        """
        reader = CardReader.for_collection(col, self._lapsed)
        if note_ids is None:
            notes = self._all_notes(col, reader)
            strays = self._strays(col, reader)
        else:
            notes = [n for n in (self._note(col, reader, i) for i in note_ids) if n]
            strays = []
        today = anki_compat.collection_today(col)
        remaining = {
            name: budget.remaining(today) for name, budget in self.budgets.items()
        }
        catch_up = self._catch_up and note_ids is None
        self.plan = self._planner.plan(
            notes, strays, budgets=remaining, catch_up=catch_up
        )
        self.caught_up = catch_up
        for name, count in self.plan.released_by_type.items():
            if name in self.budgets:
                self.budgets[name] = self.budgets[name].spent(today, count)
        return self._apply(col, self.plan, join_step=join_step)

    @classmethod
    def clear_all(cls, col: Any) -> Any:
        """Remove every Omnia mark, unsuspending what Omnia locked (the plugin is switched off).

        The stage records go too, so a switched-off feature leaves no Omnia key on any card.
        """
        reader = CardReader(col, use_fsrs=False)
        plan = SweepPlan()
        stage_only = []
        for cid in _marked_card_ids(col):
            card = anki_compat.get_card(cid, col)
            if card_mark(card) is not None:
                plan.add_clear(reader.sweep_card(card))
            else:
                stage_only.append(cid)
        plan.clear.extend(stage_only)
        return cls._apply(col, plan, join_step=None)

    # --- reading ----------------------------------------------------------------------
    def _all_notes(self, col: Any, reader: CardReader) -> list[SweepNote]:
        notes: list[SweepNote] = []
        for name, setup in self._setups.items():
            chain = self._chains[name]
            if not chain.gated():
                continue  # nothing waits for anything in this note type
            mid = anki_compat.note_type_id(name, col)
            if mid is None:
                continue  # configured, but not in this collection
            # mid:, never note:"<name>" — that is a glob, and "Vocab_EN" would also sweep (and
            # lock) the cards of an unconfigured "Vocab EN".
            query = f"mid:{mid}"
            by_note: dict[int, list[SweepCard]] = {}
            for cid in anki_compat.find_card_ids(query, col):
                card = anki_compat.get_card(cid, col)
                by_note.setdefault(int(card.nid), []).append(reader.sweep_card(card))
            notes.extend(
                SweepNote(nid, chain, tuple(cards), name, setup.policy)
                for nid, cards in by_note.items()
            )
        return notes

    def _note(self, col: Any, reader: CardReader, note_id: int) -> Optional[SweepNote]:
        cards = [
            anki_compat.get_card(cid, col)
            for cid in anki_compat.find_card_ids(f"nid:{int(note_id)}", col)
        ]
        if not cards:
            return None  # deleted since the answer
        name = anki_compat.card_note_type_name(cards[0])
        setup = self._setups.get(name)
        if setup is None or not self._chains[name].gated():
            return None
        return SweepNote(
            int(note_id),
            self._chains[name],
            tuple(reader.sweep_card(c) for c in cards),
            name,
            setup.policy,
        )

    def _strays(self, col: Any, reader: CardReader) -> list[SweepCard]:
        strays = []
        for cid in anki_compat.find_card_ids(f"has-cd:{MARK_KEY}", col):
            card = anki_compat.get_card(cid, col)
            chain = self._chains.get(anki_compat.card_note_type_name(card))
            template = anki_compat.card_template_name(card)
            if chain is None or chain.prerequisite(template) is None:
                strays.append(reader.sweep_card(card))
        return strays

    # --- writing ----------------------------------------------------------------------
    @staticmethod
    def _apply(col: Any, plan: SweepPlan, *, join_step: Optional[int]) -> Any:
        """Write ``plan`` as one undo step (nothing at all when empty).

        Each card is loaded once and every custom-data edit lands on that one object. A card
        whose custom data has no room left for the lock mark is left unlocked rather than
        suspended without one: an unmarked suspension is indistinguishable from the user's,
        so nothing would ever release it.
        """
        edits: dict[int, dict[str, Any]] = {}
        for cid in plan.lock:
            edits.setdefault(cid, {})[MARK_KEY] = Mark.LOCKED.value
        for cid in plan.release:
            edits.setdefault(cid, {})[MARK_KEY] = Mark.UNLOCKED.value
        for cid in plan.clear:
            edits.setdefault(cid, {}).update({MARK_KEY: None, STAGE_KEY: None})

        updated = []
        refused: set[int] = set()
        held: set[int] = set()
        holds = CardHolds.now()
        for cid, changes in edits.items():
            card = anki_compat.get_card(cid, col)
            data = anki_compat.card_custom_data(card)
            if holds.held_by_others(data, OWNER):
                # Another component locked it since the sweep read it: only our mark changes.
                held.add(cid)
            for key, value in changes.items():
                if value is None:
                    data.pop(key, None)
                else:
                    data[key] = value
            if anki_compat.set_card_custom_data(card, data):
                updated.append(card)
            else:
                refused.add(cid)
        plan.unsuspend[:] = [cid for cid in plan.unsuspend if cid not in held]
        # A card whose mark could not be written must not change state either: suspended
        # without the lock mark it would be indistinguishable from the user's suspension, and
        # unsuspended while still marked locked it would be locked by nothing.
        for ids in (plan.lock, plan.release, plan.unsuspend, plan.front):
            ids[:] = [cid for cid in ids if cid not in refused]
        if refused:
            logger.warning(
                "memory_stage: %d card(s) have no custom-data room for Omnia's mark; "
                "left as they are",
                len(refused),
            )
        return anki_compat.apply_card_changes(
            col,
            undo_label=UNDO_LABEL,
            updated=updated,
            suspend=plan.lock,
            unsuspend=plan.unsuspend,
            bury=plan.bury,
            to_front=plan.front,
            join_step=join_step,
        )


class SweepRunner:
    """Runs sweeps one at a time on the collection thread, coalescing requests.

    A sweep requested while another runs is not dropped and not queued per request: the pending
    note ids are pooled, or upgraded to one full sweep, and run once the current one finishes. Answering ten cards in a row while a full sweep runs costs one extra
    small sweep, not ten.

    A pooled batch joins an answer's undo step only when every request in it named the SAME
    step; batches mixing several answers (or a full sweep) get a named step of their own, since
    folding them into one answer would make that answer's undo take back the others' effects.
    """

    def __init__(
        self,
        make_sweeper: Callable[[], CollectionSweeper],
        log: logging.Logger,
        on_swept: Optional[Callable[[CollectionSweeper], None]] = None,
    ) -> None:
        """Create a runner.

        Args:
            make_sweeper: Builds a sweeper from the CURRENT settings, lapses and budget.
            log: Where the one summary line per sweep goes.
            on_swept: Main-thread callback after each successful sweep.
        """
        self._make_sweeper = make_sweeper
        self._log = log
        self._on_swept = on_swept
        self._running = False
        self._closed = False
        self._pending_full = False
        self._pending_notes: set[int] = set()
        self._pending_steps: set[Optional[int]] = set()
        self._pending_initiator: Any = None

    def request(
        self,
        note_ids: Optional[Iterable[int]] = None,
        *,
        initiator: Any = None,
        join_step: Optional[int] = None,
    ) -> None:
        """Sweep ``note_ids`` (or everything, for None) now, or once the running sweep ends.

        Args:
            note_ids: The notes to sweep; None for a full sweep.
            initiator: Passed to the ``CollectionOp`` (see
                :func:`~omnia.core.system.anki_compat.run_collection_op`).
            join_step: The undo step of the answer that caused this request (see
                :meth:`CollectionSweeper.run`).
        """
        if self._closed:
            return
        ids = None if note_ids is None else {int(n) for n in note_ids}
        if self._running:
            if ids is None:
                self._pending_full = True
            else:
                self._pending_notes |= ids
            self._pending_steps.add(join_step)
            self._pending_initiator = initiator
            return
        self._start(ids, initiator, join_step)

    def close(self) -> None:
        """Start nothing more (the plugin is being disabled)."""
        self._closed = True
        self._pending_full = False
        self._pending_notes.clear()
        self._pending_steps.clear()

    def _start(
        self,
        ids: Optional[set[int]],
        initiator: Any,
        join_step: Optional[int],
    ) -> None:
        self._running = True
        sweeper = self._make_sweeper()
        scope = "all notes" if ids is None else f"{len(ids)} note(s)"
        anki_compat.run_collection_op(
            lambda col: sweeper.run(col, ids, join_step),
            on_success=lambda _changes: self._finished(sweeper, scope),
            on_failure=self._failed,
            initiator=initiator,
        )

    def _finished(self, sweeper: CollectionSweeper, scope: str) -> None:
        self._log.info("memory_stage: swept %s: %s", scope, sweeper.plan.summary())
        if self._on_swept is not None and not self._closed:
            self._on_swept(sweeper)
        self._next()

    def _failed(self, exc: Exception) -> None:
        # A background sweep is never worth a modal error dialog in the middle of a review;
        # the next trigger (an answer, a sync, the next profile open) simply tries again.
        self._log.error("memory_stage: sweep failed: %s", exc, exc_info=exc)
        self._next()

    def _next(self) -> None:
        self._running = False
        if self._closed:
            return
        initiator, self._pending_initiator = self._pending_initiator, None
        steps, self._pending_steps = self._pending_steps, set()
        join_step = next(iter(steps)) if len(steps) == 1 else None
        if self._pending_full:
            self._pending_full = False
            self._pending_notes.clear()
            self._start(None, initiator, None)
        elif self._pending_notes:
            ids, self._pending_notes = self._pending_notes, set()
            self._start(ids, initiator, join_step)


def _marked_card_ids(col: Any) -> list[int]:
    """Every card carrying either Omnia key."""
    ids = set(anki_compat.find_card_ids(f"has-cd:{MARK_KEY}", col))
    ids.update(anki_compat.find_card_ids(f"has-cd:{STAGE_KEY}", col))
    return sorted(ids)


def _state(card: Any) -> CardState:
    try:
        return CardState(int(getattr(card, "type", 0)))
    except ValueError:
        return CardState.REVIEW
