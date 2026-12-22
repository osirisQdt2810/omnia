"""The sweep glue against a fake collection: what it reads, what it writes, in how many steps."""

from __future__ import annotations

import logging

import pytest

from omnia.core.system import anki_compat
from omnia.plugins.reviewing.memory_stage.relations.gate import UnlockGate
from omnia.plugins.reviewing.memory_stage.relations.sweep import (
    SweepPlanner,
    UnlockBudget,
)
from omnia.plugins.reviewing.memory_stage.relations.sweeper import (
    MARK_KEY,
    STAGE_KEY,
    UNDO_LABEL,
    CardReader,
    CollectionSweeper,
    SweepRunner,
)
from omnia.plugins.reviewing.memory_stage.stages.memory import CardState
from omnia.plugins.reviewing.memory_stage.stages.template_spec import (
    NoteTypeSetup,
    TemplateSpec,
)
from tests.plugins.reviewing.memory_stage.memory_stage_fakes import (
    NOW,
    TODAY,
    FakeCollection,
)


def _setups(*gated: str, name: str = "Vocab") -> dict[str, NoteTypeSetup]:
    """``name`` with a Typed card that each of ``gated`` opens after."""
    templates = {"Typed": TemplateSpec("Typed")}
    templates.update({t: TemplateSpec(t, unlocks_after="Typed") for t in gated})
    return {name: NoteTypeSetup(name, templates=templates)}


_SETUPS = _setups("Synonym")


def _sweeper(budget: UnlockBudget | None = None) -> CollectionSweeper:
    budgets = {"Vocab": budget} if budget is not None else None
    return CollectionSweeper(_SETUPS, SweepPlanner(UnlockGate()), budgets=budgets)


def _front_sweeper(*, catch_up: bool = False) -> CollectionSweeper:
    planner = SweepPlanner(UnlockGate(), release_to_front=True)
    return CollectionSweeper(_SETUPS, planner, catch_up=catch_up)


def _word(col: FakeCollection, nid: int, *, stability: float) -> None:
    """A note whose typed card was reviewed yesterday with ``stability``."""
    col.add(
        nid * 10,
        nid,
        "Typed",
        ctype=2,
        ivl=int(stability),
        due=TODAY + 5,
        stability=stability,
        days_since_review=1,
    )


@pytest.fixture(autouse=True)
def _frozen_clock(monkeypatch):
    monkeypatch.setattr("time.time", lambda: NOW)


class TestCardReader:
    def test_reads_fsrs_memory(self):
        col = FakeCollection()
        card = col.add(
            1,
            1,
            "Typed",
            ctype=2,
            ivl=9,
            stability=30.0,
            days_since_review=30,
        )

        memory = CardReader.for_collection(col, frozenset({1})).memory(card)

        assert memory.state is CardState.REVIEW
        assert memory.recall.stability_days == 30.0
        assert memory.recall.retrievability == pytest.approx(0.9)
        assert memory.lapsed_this_session is True

    def test_without_fsrs_the_interval_stands_in(self):
        col = FakeCollection(fsrs=False)
        card = col.add(1, 1, "Typed", ctype=2, ivl=9, due=TODAY - 1, stability=30.0)

        recall = CardReader.for_collection(col).memory(card).recall

        assert recall.stability_days == 9.0
        assert recall.elapsed_days == 10.0  # due - ivl = the day it was reviewed

    def test_sweep_card_reads_the_queue_and_the_mark(self):
        col = FakeCollection()
        card = col.add(1, 1, "Synonym", queue=-1, custom={MARK_KEY: "locked"})

        swept = CardReader.for_collection(col).sweep_card(card)

        assert swept.suspended and not swept.buried
        assert swept.mark is not None and swept.mark.value == "locked"


class TestFullSweep:
    def test_adopts_fresh_relation_cards_in_one_named_undo_step(self):
        col = FakeCollection()
        _word(col, 1, stability=3.0)  # weak
        _word(col, 2, stability=40.0)  # secure
        weak_syn = col.add(11, 1, "Synonym")
        strong_syn = col.add(21, 2, "Synonym")
        sweeper = _sweeper(UnlockBudget(10))

        sweeper.run(col)

        assert weak_syn.queue == -1 and weak_syn.custom() == {MARK_KEY: "locked"}
        assert strong_syn.queue == 0 and strong_syn.custom() == {MARK_KEY: "unlocked"}
        assert col.names() == ["undo_entry", "update", "suspend", "merge"]
        assert col.calls[0] == ("undo_entry", UNDO_LABEL)
        assert sweeper.budgets["Vocab"] == UnlockBudget(10, TODAY, 1)

    def test_a_second_sweep_writes_nothing(self):
        col = FakeCollection()
        _word(col, 1, stability=3.0)
        col.add(11, 1, "Synonym")
        _sweeper().run(col)
        col.calls.clear()

        _sweeper().run(col)

        assert col.calls == []  # no empty undo entry either

    def test_never_touches_a_card_the_user_suspended(self):
        col = FakeCollection()
        _word(col, 1, stability=40.0)
        mine = col.add(11, 1, "Synonym", queue=-1)

        _sweeper().run(col)

        assert mine.queue == -1 and mine.custom_data == ""
        assert col.calls == []

    def test_clears_a_stray_mark_left_by_an_unconfigured_note_type(self):
        col = FakeCollection()
        stray = col.add(
            5,
            5,
            "Synonym",
            note_type="Old",
            queue=-1,
            custom={MARK_KEY: "locked", "x": 1},
        )

        _sweeper().run(col)

        assert stray.queue == 0
        assert stray.custom() == {"x": 1}  # a foreign key survives

    def test_a_look_alike_note_type_is_never_swept(self):
        # `note:"Vocab_EN"` is a glob in Anki's search, and also matches "Vocab EN"; a sweep
        # querying by name would lock the cards of a note type nobody configured.
        col = FakeCollection()
        setups = _setups("Synonym", name="Vocab_EN")
        col.add(10, 1, "Typed", note_type="Vocab_EN", ctype=2, ivl=3, stability=3.0)
        mine = col.add(11, 1, "Synonym", note_type="Vocab_EN")
        col.add(20, 2, "Typed", note_type="Vocab EN", ctype=2, ivl=3, stability=3.0)
        other = col.add(21, 2, "Synonym", note_type="Vocab EN")
        assert other.id in col.find_cards('note:"Vocab_EN"')  # the trap is real

        CollectionSweeper(setups, SweepPlanner(UnlockGate())).run(col)

        assert mine.queue == -1
        assert other.queue == 0 and other.custom_data == ""

    def test_a_release_with_no_room_for_its_mark_changes_nothing(self):
        col = FakeCollection()
        _word(col, 1, stability=40.0)
        # "locked" fits, "unlocked" would not: the card must stay locked AND suspended.
        pad = "x" * (98 - len('{"omwl":"locked","p":""}'))  # 98 bytes; +2 = 100
        stuck = col.add(
            11, 1, "Synonym", queue=-1, custom={MARK_KEY: "locked", "p": pad}
        )
        sweeper = _sweeper()

        sweeper.run(col)

        assert stuck.queue == -1
        assert stuck.custom()[MARK_KEY] == "locked"
        assert sweeper.plan.release == sweeper.plan.unsuspend == []

    def test_keeps_other_custom_data_keys(self):
        col = FakeCollection()
        _word(col, 1, stability=3.0)
        syn = col.add(11, 1, "Synonym", custom={"v": 3})

        _sweeper().run(col)

        assert syn.custom() == {"v": 3, MARK_KEY: "locked"}

    def test_does_not_suspend_a_card_with_no_room_for_the_mark(self):
        col = FakeCollection()
        _word(col, 1, stability=3.0)
        full = col.add(11, 1, "Synonym", custom={"pad": "x" * 85})

        _sweeper().run(col)

        assert (
            full.queue == 0
        )  # unmarked suspension would be indistinguishable from the user's


class TestPerNoteSweep:
    def test_joins_the_answers_undo_step_and_writes_no_stage(self):
        col = FakeCollection()
        _word(col, 1, stability=3.0)
        syn = col.add(11, 1, "Synonym")
        step = col.answered()

        _sweeper().run(col, [1], join_step=step)

        assert "undo_entry" not in col.names()
        assert ("merge", 42) in col.calls
        assert col.cards[10].custom() == {}  # ADR-091: no stage is recorded
        assert syn.queue == -1

    def test_an_answer_no_longer_on_top_is_not_joined(self):
        col = FakeCollection()
        _word(col, 1, stability=3.0)
        col.add(11, 1, "Synonym")
        step = col.answered(42)
        col.answered(43)  # the user did something else in between

        _sweeper().run(col, [1], join_step=step)

        assert col.calls[0] == ("undo_entry", UNDO_LABEL)


class TestBudgetsPerNoteType:
    def test_the_count_spends_the_note_types_own_budget(self):
        col = FakeCollection()
        _word(col, 1, stability=40.0)
        _word(col, 2, stability=50.0)
        col.add(11, 1, "Synonym")
        col.add(21, 2, "Synonym")
        sweeper = _sweeper(UnlockBudget(1))

        sweeper.run(col)

        assert sweeper.budgets["Vocab"] == UnlockBudget(1, TODAY, 1)
        assert col.cards[21].custom() == {MARK_KEY: "unlocked"}  # the stronger one
        assert col.cards[11].custom() == {MARK_KEY: "locked"}


class TestReleaseToFront:
    def test_released_cards_move_to_the_front_in_the_releases_undo_step(self):
        col = FakeCollection()
        _word(col, 1, stability=40.0)
        locked = col.add(
            11, 1, "Synonym", queue=-1, due=4200, custom={MARK_KEY: "locked"}
        )
        fresh = col.add(12, 1, "Antonym", due=4201)
        planner = SweepPlanner(UnlockGate(), release_to_front=True)

        CollectionSweeper(_setups("Synonym", "Antonym"), planner).run(col)

        assert locked.queue == 0 and (locked.due, fresh.due) == (0, 1)
        assert col.names() == ["undo_entry", "update", "unsuspend", "to_front", "merge"]
        assert col.calls[3][2]["shift_existing"] is False

    def test_a_studied_card_released_is_never_repositioned(self):
        col = FakeCollection()
        _word(col, 1, stability=40.0)
        studied = col.add(
            11, 1, "Synonym", ctype=2, ivl=3, due=TODAY + 2, custom={MARK_KEY: "locked"}
        )

        _front_sweeper().run(col)

        assert studied.custom() == {MARK_KEY: "unlocked"}
        assert studied.due == TODAY + 2
        assert "to_front" not in col.names()

    def test_off_keeps_the_old_place_in_the_queue(self):
        col = FakeCollection()
        _word(col, 1, stability=40.0)
        locked = col.add(
            11, 1, "Synonym", queue=-1, due=4200, custom={MARK_KEY: "locked"}
        )

        _sweeper().run(col)

        assert locked.queue == 0 and locked.due == 4200
        assert "to_front" not in col.names()

    def test_a_release_with_no_room_for_its_mark_is_not_moved(self):
        col = FakeCollection()
        _word(col, 1, stability=40.0)
        pad = "x" * (98 - len('{"omwl":"locked","p":""}'))
        stuck = col.add(
            11, 1, "Synonym", queue=-1, due=4200, custom={MARK_KEY: "locked", "p": pad}
        )

        _front_sweeper().run(col)

        assert stuck.due == 4200
        assert "to_front" not in col.names()

    def test_the_catch_up_moves_earlier_releases_on_a_full_sweep(self):
        col = FakeCollection()
        _word(col, 1, stability=40.0)
        earlier = col.add(11, 1, "Synonym", due=4200, custom={MARK_KEY: "unlocked"})
        sweeper = _front_sweeper(catch_up=True)

        sweeper.run(col)

        assert earlier.due == 0
        assert sweeper.caught_up is True
        assert col.names() == ["undo_entry", "to_front", "merge"]

    def test_a_per_note_sweep_never_catches_up(self):
        col = FakeCollection()
        _word(col, 1, stability=40.0)
        earlier = col.add(11, 1, "Synonym", due=4200, custom={MARK_KEY: "unlocked"})
        sweeper = _front_sweeper(catch_up=True)

        sweeper.run(col, [1], join_step=col.answered())

        assert earlier.due == 4200
        assert sweeper.caught_up is False
        assert col.calls == []


class TestClearAll:
    def test_unsuspends_what_omnia_locked_and_removes_every_key(self):
        col = FakeCollection()
        locked = col.add(1, 1, "Synonym", queue=-1, custom={MARK_KEY: "locked"})
        unlocked = col.add(2, 1, "Synonym", custom={MARK_KEY: "unlocked"})
        staged = col.add(3, 1, "Typed", ctype=2, custom={STAGE_KEY: 1, "v": 2})
        mine = col.add(4, 1, "Synonym", queue=-1)

        CollectionSweeper.clear_all(col)

        assert locked.queue == 0 and locked.custom_data == ""
        assert unlocked.custom_data == ""
        assert staged.custom() == {"v": 2}
        assert mine.queue == -1


class _FakeOps:
    """Captures run_collection_op calls instead of running them on a thread."""

    def __init__(self) -> None:
        self.pending: list[dict] = []

    def __call__(
        self, op, *, on_success=None, on_failure=None, initiator=None, parent=None
    ):
        self.pending.append(
            {"op": op, "ok": on_success, "fail": on_failure, "initiator": initiator}
        )

    def finish(self, col) -> None:
        job = self.pending.pop(0)
        job["ok"](job["op"](col))


class TestSweepRunner:
    @pytest.fixture
    def ops(self, monkeypatch) -> _FakeOps:
        fake = _FakeOps()
        monkeypatch.setattr(anki_compat, "run_collection_op", fake)
        return fake

    def _runner(self, swept: list) -> SweepRunner:
        return SweepRunner(_sweeper, logging.getLogger("test"), swept.append)

    def test_requests_during_a_sweep_coalesce_into_one(self, ops):
        col = FakeCollection()
        col.add(5, 2, "Typed", ctype=2)
        swept: list = []
        runner = self._runner(swept)

        runner.request(None)
        runner.request([1])
        runner.request([2], initiator="reviewer")

        assert len(ops.pending) == 1  # one at a time
        ops.finish(col)
        assert len(ops.pending) == 1  # the two pooled into one
        assert ops.pending[0]["initiator"] == "reviewer"
        ops.finish(col)
        assert ops.pending == [] and len(swept) == 2

    def test_a_pooled_batch_from_one_answer_joins_it(self, ops):
        col = FakeCollection()
        col.add(10, 1, "Typed", ctype=2)
        runner = self._runner([])
        runner.request(None)
        runner.request([1], join_step=42)
        runner.request([1], join_step=42)
        ops.finish(col)
        col.add(11, 1, "Synonym")  # a fresh card the per-note sweep locks: a write
        col.answered(42)
        col.calls.clear()

        ops.finish(col)

        assert ("merge", 42) in col.calls
        assert ("undo_entry", UNDO_LABEL) not in col.calls

    def test_a_pooled_batch_from_several_answers_gets_its_own_step(self, ops):
        col = FakeCollection()
        col.add(10, 1, "Typed", ctype=2)
        runner = self._runner([])
        runner.request(None)
        runner.request([1], join_step=42)
        runner.request([2], join_step=43)
        ops.finish(col)
        col.add(11, 1, "Synonym")  # a fresh card the per-note sweep locks: a write
        col.answered(43)
        col.calls.clear()

        ops.finish(col)

        assert col.calls[0] == ("undo_entry", UNDO_LABEL)

    def test_a_full_request_absorbs_pending_notes(self, ops):
        col = FakeCollection()
        runner = self._runner([])

        runner.request([1])
        runner.request([2])
        runner.request(None)
        ops.finish(col)
        ops.finish(col)

        assert ops.pending == []

    def test_a_closed_runner_starts_nothing(self, ops):
        runner = self._runner([])
        runner.request([1])
        runner.close()
        runner.request(None)
        ops.finish(FakeCollection())

        assert ops.pending == []

    def test_a_failure_logs_and_moves_on(self, ops, caplog):
        runner = self._runner([])
        runner.request([1])
        runner.request([2])

        job = ops.pending.pop(0)
        with caplog.at_level(logging.ERROR):
            job["fail"](RuntimeError("boom"))

        assert "sweep failed" in caplog.text
        assert len(ops.pending) == 1


class TestCardHolds:
    """ADR-107: Study Path's holds are read with every card and checked again at write time."""

    @pytest.fixture(autouse=True)
    def _study_path_holds(self):
        from omnia.core.components.services import CardHolds, HoldMark

        CardHolds.declare(HoldMark("study_path", "omsp", "l"))
        yield
        CardHolds.withdraw("study_path")

    def test_the_reader_says_a_card_is_held_elsewhere(self):
        col = FakeCollection()
        card = col.add(1, 1, "Synonym", queue=-1, custom={"omsp": "l"})

        assert CardReader.for_collection(col).sweep_card(card).held_elsewhere

    def test_a_card_held_by_study_path_is_adopted_and_stays_suspended(self):
        col = FakeCollection()
        _word(col, 1, stability=3.0)
        held = col.add(11, 1, "Synonym", queue=-1, custom={"omsp": "l"})

        _sweeper().run(col)

        assert held.queue == -1
        assert held.custom() == {"omsp": "l", MARK_KEY: "locked"}

    def test_a_release_never_unsuspends_what_study_path_holds(self):
        col = FakeCollection()
        _word(col, 1, stability=40.0)
        held = col.add(
            11, 1, "Synonym", queue=-1, custom={"omsp": "l", MARK_KEY: "locked"}
        )

        _sweeper().run(col)

        assert held.queue == -1 and held.custom()[MARK_KEY] == "unlocked"
        assert "unsuspend" not in col.names()

    def test_a_hold_taken_after_the_read_is_honoured_at_write_time(self, monkeypatch):
        from omnia.plugins.reviewing.memory_stage.relations import sweeper as module

        col = FakeCollection()
        _word(col, 1, stability=40.0)
        locked = col.add(11, 1, "Synonym", queue=-1, custom={MARK_KEY: "locked"})
        sweeper = _sweeper()
        real_plan = sweeper._planner.plan

        def plan_then_lock(*args, **kwargs):
            # Study Path's sweep lands between this sweep's read and its write.
            plan = real_plan(*args, **kwargs)
            locked.custom_data = '{"omwl":"locked","omsp":"l"}'
            return plan

        monkeypatch.setattr(sweeper._planner, "plan", plan_then_lock)

        sweeper.run(col)

        assert locked.queue == -1
        assert sweeper.plan.unsuspend == []
        assert module.CardHolds.now().holders(locked.custom()) == {"study_path"}

    def test_switching_off_leaves_study_paths_cards_suspended(self):
        col = FakeCollection()
        both = col.add(
            1, 1, "Synonym", queue=-1, custom={"omsp": "l", MARK_KEY: "locked"}
        )

        CollectionSweeper.clear_all(col)

        assert both.queue == -1 and both.custom() == {"omsp": "l"}
