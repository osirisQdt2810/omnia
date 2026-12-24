"""The release plan: lock, release in teaching order under the caps, never touch the learner's."""

from __future__ import annotations

import pytest

from omnia.plugins.samples.sample.shared_features.study_path.rules import (
    LOCKED,
    MARK_KEY,
    RELEASED,
    DailyBudget,
    PathCard,
    PathGate,
    PathPlan,
    PathSnapshot,
    Role,
    UnlockPlanner,
)
from omnia.plugins.samples.sample.shared_features.study_path.topics import TopicTree
from tests.plugins.samples.sample.shared_features.study_path.path_fakes import (
    EVAL,
    RAG,
    RULES,
    card,
)

_L = {MARK_KEY: LOCKED}
_U = {MARK_KEY: RELEASED}


def _lessons(
    secure: int, total: int = 10, topic=RAG, note0: int = 900
) -> list[PathCard]:
    """Learn cards of ``topic``, ``secure`` of them secure."""
    return [
        card(
            Role.LEARN,
            note=note0 + i,
            topics=frozenset({topic}),
            ctype=2 if i < secure else 0,
            secure=i < secure,
            reps=1 if i < secure else 0,
        )
        for i in range(total)
    ]


def _plan(cards, budgets=None, *, front=False, lock_started=False, strays=()):
    snapshot = PathSnapshot(cards=tuple(cards), strays=tuple(strays), today=200)
    tree = TopicTree()
    for c in snapshot.cards:
        if c.role is not Role.NONE and not c.set_aside_by_user:
            tree.add(c.topics, c.role.value, secure=c.secure, started=c.reps > 0)
    planner = UnlockPlanner(
        PathGate(tree, RULES), release_to_front=front, lock_started=lock_started
    )
    return planner.plan(snapshot, budgets or {})


class TestLocking:
    def test_a_fresh_practice_note_waits_locked(self):
        ask = card(note=1)

        plan = _plan([*_lessons(2), ask])

        assert plan.lock == [ask.card_id] and plan.release == []

    def test_a_started_note_is_never_locked(self):
        studied = card(note=1, ctype=2, reps=3)
        fresh = card(note=1)

        plan = _plan([*_lessons(2), studied, fresh])

        assert plan.lock == []

    def test_lock_started_notes_when_asked(self):
        studied = card(note=1, ctype=2, reps=3)
        fresh = card(note=1)

        plan = _plan([*_lessons(2), studied, fresh], lock_started=True)

        assert plan.lock == [fresh.card_id]  # a studied card itself never

    def test_a_card_the_learner_suspended_is_never_touched(self):
        mine = card(note=1, queue=-1)

        for lessons in (_lessons(2), _lessons(10)):
            plan = _plan([*lessons, mine])
            assert plan.is_empty

    def test_a_released_card_is_never_locked_again(self):
        released = card(note=1, custom=_U)

        plan = _plan([*_lessons(2), released])  # the topic dipped below the bar

        assert plan.is_empty

    def test_a_card_only_another_component_holds_is_adopted(self):
        held = card(note=1, queue=-1, held_elsewhere=True)

        plan = _plan([*_lessons(2), held])

        assert plan.lock == [held.card_id]


class TestReleasing:
    def test_a_ready_note_opens_within_the_cap(self):
        locked = card(note=1, queue=-1, custom=_L)

        plan = _plan([*_lessons(9), locked], {Role.PRACTICE: 3})

        assert plan.release == plan.unsuspend == [locked.card_id]
        assert plan.released_notes == {Role.PRACTICE: [1]}

    def test_never_seen_cards_of_a_ready_note_are_marked_released(self):
        fresh = card(note=1)

        plan = _plan([*_lessons(9), fresh])

        assert plan.release == [fresh.card_id] and plan.unsuspend == []

    def test_teaching_order_picks_the_earliest_queue_position(self):
        late = card(note=1, queue=-1, custom=_L, position=50)
        early = card(note=2, queue=-1, custom=_L, position=7)

        plan = _plan([*_lessons(9), late, early], {Role.PRACTICE: 1})

        assert plan.release == [early.card_id]
        assert plan.released_notes == {Role.PRACTICE: [2]}

    def test_over_the_cap_waits_and_opens_another_day(self):
        first = card(note=1, queue=-1, custom=_L, position=1)
        fresh = card(note=2, position=2)

        plan = _plan([*_lessons(9), first, fresh], {Role.PRACTICE: 1})

        assert plan.release == [first.card_id]
        assert plan.lock == [fresh.card_id]  # over today's cap: as if not ready yet

    def test_a_cap_of_none_is_no_limit(self):
        notes = [card(note=n, queue=-1, custom=_L) for n in range(1, 6)]

        plan = _plan([*_lessons(9), *notes], {Role.PRACTICE: None})

        assert len(plan.released_notes[Role.PRACTICE]) == 5

    def test_a_cap_of_zero_left_opens_nothing(self):
        locked = card(note=1, queue=-1, custom=_L)

        plan = _plan([*_lessons(9), locked], {Role.PRACTICE: 0})

        assert plan.release == []

    def test_a_card_held_elsewhere_is_released_but_stays_suspended(self):
        both = card(note=1, queue=-1, custom=_L, held_elsewhere=True)

        plan = _plan([*_lessons(9), both])

        assert plan.release == [both.card_id] and plan.unsuspend == []

    def test_mock_and_practice_spend_their_own_caps(self):
        practice_cards = _lessons(10, topic=RAG, note0=500)
        practiced = [
            card(note=600 + i, ctype=2, reps=2, secure=True) for i in range(10)
        ]
        ask = card(note=1, queue=-1, custom=_L)
        mock = card(Role.MOCK, note=2, queue=-1, custom=_L)

        plan = _plan(
            [*practice_cards, *practiced, ask, mock],
            {Role.PRACTICE: 1, Role.MOCK: 1},
        )

        assert plan.released_notes == {Role.PRACTICE: [1], Role.MOCK: [2]}


class TestTheLearnersChoice:
    def test_an_unsuspended_lock_becomes_released_at_no_cost(self):
        undone = card(
            note=1, custom=_L
        )  # marked locked, but the learner unsuspended it

        plan = _plan([*_lessons(2), undone], {Role.PRACTICE: 0})

        assert plan.release == [undone.card_id]
        assert plan.released_notes == {} and plan.unsuspend == []


class TestClearing:
    def test_strays_are_cleared_and_unsuspended_when_only_ours(self):
        stray = card(Role.NONE, note=7, queue=-1, custom=_L)
        shared = card(Role.NONE, note=8, queue=-1, custom=_L, held_elsewhere=True)

        plan = _plan(_lessons(2), strays=[stray, shared])

        assert plan.clear == [stray.card_id, shared.card_id]
        assert plan.unsuspend == [stray.card_id]

    def test_a_note_whose_topic_tags_went_is_cleared(self):
        bare = card(note=1, topics=frozenset(), queue=-1, custom=_L)

        plan = _plan([*_lessons(2), bare])

        assert plan.clear == [bare.card_id] and plan.unsuspend == [bare.card_id]

    def test_a_learn_card_carrying_a_mark_is_cleared(self):
        marked = card(Role.LEARN, note=1, custom=_U)

        plan = _plan([marked])

        assert plan.clear == [marked.card_id]


class TestReleaseToTheFront:
    def test_earlier_releases_first_then_new_ones_by_position(self):
        earlier = card(note=1, custom=_U, position=0)
        opened = card(note=2, queue=-1, custom=_L, position=4000)

        plan = _plan([*_lessons(9), earlier, opened], front=True)

        assert plan.front == [earlier.card_id, opened.card_id]

    def test_nothing_opened_moves_nothing(self):
        earlier = card(note=1, custom=_U, position=10)

        plan = _plan([*_lessons(9), earlier], front=True)

        assert plan.front == []

    def test_a_card_held_elsewhere_is_not_moved(self):
        opened = card(note=2, queue=-1, custom=_L, position=10)
        chained = card(note=2, ord=1, queue=-1, custom=_L, held_elsewhere=True)

        plan = _plan([*_lessons(9), opened, chained], front=True)

        assert plan.front == [opened.card_id]


class TestDailyBudget:
    def test_counts_per_day_and_rolls_over(self):
        budget = DailyBudget(3).spent(200, 2)

        assert budget.remaining(200) == 1
        assert budget.remaining(201) == 3
        assert budget.stored() == {"day": 200, "count": 2}

    def test_zero_cap_is_no_limit(self):
        assert DailyBudget(0).remaining(200) is None

    @pytest.mark.parametrize("stored", [None, "x", {"day": "?"}])
    def test_unreadable_stored_counts_as_a_fresh_day(self, stored):
        assert DailyBudget.from_stored(2, stored) == DailyBudget(2)

    def test_reads_what_it_stored(self):
        assert DailyBudget.from_stored(2, {"day": 5, "count": 1}) == DailyBudget(
            2, 5, 1
        )


class TestPlan:
    def test_summary_is_counts_only(self):
        plan = _plan([*_lessons(9), card(note=1, queue=-1, custom=_L)])

        assert plan.summary() == (
            "locked=0 released=1 cleared=0 unsuspended=1 to_front=0 notes_opened=1"
        )
        assert not plan.is_empty and plan.opened == 1

    def test_two_topics_wait_for_both(self):
        ask = card(note=1, topics=frozenset({RAG, EVAL}), queue=-1, custom=_L)

        plan = _plan([*_lessons(9), *_lessons(2, topic=EVAL, note0=700), ask])

        assert plan.release == []


class TestPlansOfSeveralPaths:
    """ADR-128: every path's plan is written as one, then each is trimmed to what was."""

    def test_joined_they_write_every_card_in_path_order(self):
        first = PathPlan(lock=[1], release=[2], unsuspend=[2], front=[2])
        first.released_notes[Role.PRACTICE] = [20]
        second = PathPlan(lock=[3], clear=[4], released_notes={Role.MOCK: [40]})

        joined = PathPlan.joined([first, second])

        assert (joined.lock, joined.release, joined.clear) == ([1, 3], [2], [4])
        assert (joined.unsuspend, joined.front) == ([2], [2])
        assert joined.released_notes == {Role.PRACTICE: [20], Role.MOCK: [40]}
        assert joined.opened == 2
        assert first.lock == [1]  # the paths' own plans are left as they are

    def test_each_keeps_only_what_the_write_kept(self):
        plan = PathPlan(lock=[1, 2], release=[3], unsuspend=[3], front=[3])
        written = PathPlan(lock=[2, 9], release=[3], unsuspend=[], front=[3])

        plan.keep_written(written)

        assert (plan.lock, plan.release, plan.unsuspend, plan.front) == (
            [2],
            [3],
            [],
            [3],
        )
