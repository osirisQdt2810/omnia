"""Sweep planning of the unlock chain: lock, release, hold back — and what it must never touch."""

from __future__ import annotations

import itertools

import pytest

from omnia.plugins.reviewing.memory_stage.asking.recall import (
    CardMemory,
    CardState,
    Recall,
)
from omnia.plugins.reviewing.memory_stage.relations.chain import UnlockChain
from omnia.plugins.reviewing.memory_stage.relations.gate import UnlockGate
from omnia.plugins.reviewing.memory_stage.relations.sweep import (
    Mark,
    SweepCard,
    SweepNote,
    SweepPlanner,
    UnlockBudget,
)

_CHAIN = UnlockChain({"Synonym": "Typed", "Antonym": "Typed"})
_IDS = itertools.count(1000)

STRONG = CardMemory(CardState.REVIEW, Recall(40.0, 2.0))  # S 40, R ~0.99
WEAK = CardMemory(CardState.REVIEW, Recall(3.0, 1.0))  # S 3: not ready
AFTER_BREAK = CardMemory(CardState.REVIEW, Recall(30.0, 200.0))  # R ~0.70
NEW = CardMemory(CardState.NEW, Recall(0.0, 0.0))
STUDIED = CardMemory(CardState.REVIEW, Recall(5.0, 1.0))


def _card(template: str, memory: CardMemory = NEW, **state) -> SweepCard:
    return SweepCard(next(_IDS), template, memory, **state)


def _note(word: CardMemory, *relations: SweepCard, note_id: int = 1) -> SweepNote:
    return SweepNote(note_id, _CHAIN, (_card("Typed", word), *relations))


@pytest.fixture
def planner() -> SweepPlanner:
    return SweepPlanner(UnlockGate())


class TestAdoption:
    """Relation cards added in bulk (a new template on an existing note type)."""

    def test_a_weak_words_fresh_cards_are_locked(self, planner):
        syn, ant = _card("Synonym"), _card("Antonym")

        plan = planner.plan([_note(WEAK, syn, ant)])

        assert plan.lock == [syn.card_id, ant.card_id]
        assert plan.release == plan.unsuspend == plan.bury == []

    def test_a_secure_words_fresh_cards_stay_active_and_are_marked_unlocked(
        self, planner
    ):
        syn = _card("Synonym")

        plan = planner.plan([_note(STRONG, syn)])

        assert plan.release == [syn.card_id]
        assert plan.unsuspend == []  # never suspended: left active
        assert plan.lock == []
        assert plan.released_notes == 1

    def test_a_card_the_user_suspended_is_never_touched(self, planner):
        mine = _card("Synonym", suspended=True)  # suspended, no mark: the user's

        for word in (WEAK, STRONG):
            plan = planner.plan([_note(word, mine)])
            assert plan.is_empty, word

    def test_a_studied_relation_card_is_never_locked(self, planner):
        studied = _card("Synonym", STUDIED, due_today=False)

        plan = planner.plan([_note(WEAK, studied)])

        assert studied.card_id not in plan.lock

    def test_a_locked_card_is_not_locked_again(self, planner):
        locked = _card("Synonym", suspended=True, mark=Mark.LOCKED)

        assert planner.plan([_note(WEAK, locked)]).is_empty


class TestUnlock:
    def test_a_secure_word_releases_its_locked_cards(self, planner):
        locked = _card("Synonym", suspended=True, mark=Mark.LOCKED)

        plan = planner.plan([_note(STRONG, locked)])

        assert plan.release == [locked.card_id]
        assert plan.unsuspend == [locked.card_id]

    def test_a_locked_card_the_user_unsuspended_is_released_without_unsuspending(
        self, planner
    ):
        unsuspended = _card("Synonym", mark=Mark.LOCKED)

        plan = planner.plan([_note(STRONG, unsuspended)])

        assert plan.release == [unsuspended.card_id]
        assert plan.unsuspend == []

    def test_an_unlocked_but_unstudied_card_is_never_relocked(self, planner):
        # Released yesterday, not yet introduced, and the word dipped today.
        released = _card("Synonym", mark=Mark.UNLOCKED)

        assert planner.plan([_note(WEAK, released)]).lock == []

    def test_the_daily_cap_takes_the_strongest_words_first(self, planner):
        notes = [
            _note(
                CardMemory(CardState.REVIEW, Recall(s, 1.0)),
                _card("Synonym", suspended=True, mark=Mark.LOCKED),
                note_id=nid,
            )
            for nid, s in ((1, 25.0), (2, 90.0), (3, 50.0))
        ]

        plan = planner.plan(notes, budgets={"": 2})

        released = {
            note.note_id for note in notes if note.cards[1].card_id in plan.release
        }
        assert released == {2, 3}
        assert plan.released_notes == 2

    def test_over_the_cap_a_fresh_card_is_locked_to_wait(self, planner):
        fresh = _card("Synonym")

        plan = planner.plan([_note(STRONG, fresh)], budgets={"": 0})

        assert plan.lock == [fresh.card_id]
        assert plan.released_notes == 0

    def test_a_note_with_nothing_to_release_spends_no_budget(self, planner):
        released = _card("Synonym", STUDIED, due_today=False)

        plan = planner.plan([_note(STRONG, released)], budgets={"": 5})

        assert plan.released_notes == 0
        assert plan.is_empty


class TestHold:
    def test_a_released_word_after_a_break_buries_todays_relation_cards(self, planner):
        due = _card("Synonym", STUDIED, due_today=True)
        not_due = _card("Antonym", STUDIED, due_today=False)

        plan = planner.plan([_note(AFTER_BREAK, due, not_due)])

        assert plan.bury == [due.card_id]

    def test_a_word_failed_this_session_holds_its_relations(self, planner):
        failed = CardMemory(
            CardState.REVIEW, Recall(40.0, 1.0), lapsed_this_session=True
        )
        due = _card("Synonym", mark=Mark.UNLOCKED, due_today=True)

        assert planner.plan([_note(failed, due)]).bury == [due.card_id]

    def test_hold_never_buries_a_suspended_or_buried_card(self, planner):
        cards = (
            _card("Synonym", STUDIED, suspended=True, due_today=True),
            _card("Antonym", STUDIED, buried=True, due_today=True),
        )

        assert planner.plan([_note(AFTER_BREAK, *cards)]).bury == []

    def test_a_released_card_whose_prerequisite_is_not_in_the_note_is_open(
        self, planner
    ):
        # The note has no Typed card (a template conditional on an empty field): not gated.
        marked = _card("Synonym", suspended=True, mark=Mark.LOCKED)
        note = SweepNote(1, _CHAIN, (marked,))

        plan = planner.plan([note])

        assert plan.clear == [marked.card_id] and plan.unsuspend == [marked.card_id]
        assert plan.lock == [] and plan.release == []


class TestReleaseToFront:
    @pytest.fixture
    def front(self) -> SweepPlanner:
        return SweepPlanner(UnlockGate(), release_to_front=True)

    def test_released_new_cards_move_to_the_front_in_release_order(self, front):
        locked = _card("Synonym", suspended=True, mark=Mark.LOCKED)
        fresh = _card("Antonym")

        plan = front.plan([_note(STRONG, locked, fresh)])

        assert plan.release == plan.front == [locked.card_id, fresh.card_id]

    def test_a_released_card_already_studied_is_never_repositioned(self, front):
        # Omnia locked it, the user unsuspended and studied it: it has no queue position.
        studied = _card("Synonym", STUDIED, mark=Mark.LOCKED)

        plan = front.plan([_note(STRONG, studied)])

        assert plan.release == [studied.card_id]
        assert plan.front == []

    def test_off_releases_without_repositioning(self, planner):
        locked = _card("Synonym", suspended=True, mark=Mark.LOCKED)

        plan = planner.plan([_note(STRONG, locked)])

        assert plan.release == [locked.card_id]
        assert plan.front == []

    def test_a_word_waiting_over_the_cap_is_not_moved(self, front):
        locked = _card("Synonym", suspended=True, mark=Mark.LOCKED)

        assert front.plan([_note(STRONG, locked)], budgets={"": 0}).front == []

    def test_catch_up_brings_earlier_releases_forward_once_asked(self, front):
        waiting = _card("Synonym", mark=Mark.UNLOCKED)
        held = _card("Antonym", mark=Mark.UNLOCKED, buried=True)
        studied = _card("Family", STUDIED, mark=Mark.UNLOCKED)
        users = _card("Phrasal", mark=Mark.UNLOCKED, suspended=True)
        chain = UnlockChain(
            {t: "Typed" for t in ("Synonym", "Antonym", "Family", "Phrasal")}
        )
        note = SweepNote(
            1, chain, (_card("Typed", WEAK), waiting, held, studied, users)
        )

        assert front.plan([note]).front == []
        plan = front.plan([note], catch_up=True)

        assert plan.front == [waiting.card_id, held.card_id]
        assert plan.release == []  # moved, not released again

    def test_catch_up_alone_is_something_to_write(self, front):
        waiting = _card("Synonym", mark=Mark.UNLOCKED)

        assert not front.plan([_note(STRONG, waiting)], catch_up=True).is_empty


class TestStrays:
    def test_marked_cards_outside_the_configuration_are_cleared(self, planner):
        locked = _card("Old", suspended=True, mark=Mark.LOCKED)
        unlocked = _card("Old", mark=Mark.UNLOCKED)
        unmarked = _card("Old", suspended=True)

        plan = planner.plan([], [locked, unlocked, unmarked])

        assert plan.clear == [locked.card_id, unlocked.card_id]
        assert plan.unsuspend == [locked.card_id]


class TestUnlockBudget:
    def test_counts_per_collection_day(self):
        budget = UnlockBudget(10, day=5, count=4)

        assert budget.remaining(5) == 6
        assert budget.remaining(6) == 10  # a new day starts fresh

    def test_spending_carries_or_restarts_the_count(self):
        budget = UnlockBudget(10, day=5, count=4)

        assert budget.spent(5, 3).stored() == {"day": 5, "count": 7}
        assert budget.spent(6, 3).stored() == {"day": 6, "count": 3}

    def test_never_negative(self):
        assert UnlockBudget(2, day=1, count=9).remaining(1) == 0

    @pytest.mark.parametrize("stored", [None, "x", {"day": "?", "count": 1}])
    def test_unreadable_storage_is_a_fresh_day(self, stored):
        assert UnlockBudget.from_stored(10, stored).remaining(3) == 10

    def test_round_trips_through_storage(self):
        stored = UnlockBudget(10, 7, 2).stored()
        assert UnlockBudget.from_stored(10, stored) == UnlockBudget(10, 7, 2)


class TestBudgetsPerNoteType:
    def test_each_note_type_has_its_own_cap_and_the_strongest_go_first(self, planner):
        def note(note_type: str, stability: float, note_id: int) -> SweepNote:
            word = CardMemory(CardState.REVIEW, Recall(stability, 1.0))
            return SweepNote(
                note_id, _CHAIN, (_card("Typed", word), _card("Synonym")), note_type
            )

        notes = [note("A", 30, 1), note("A", 50, 2), note("B", 25, 3), note("B", 40, 4)]

        plan = planner.plan(notes, budgets={"A": 1, "B": 2})

        assert plan.released_by_type == {"A": 1, "B": 2}
        released = {n.note_id for n in notes if n.cards[1].card_id in plan.release}
        assert released == {2, 3, 4}  # A's strongest; both of B's

    def test_a_chain_of_three_releases_one_link_at_a_time(self, planner):
        chain = UnlockChain({"mean2word": "word2mean", "wordweb": "mean2word"})
        secure = CardMemory(CardState.REVIEW, Recall(40.0, 1.0))
        meaning, typed, web = (
            _card("word2mean", secure),
            _card("mean2word"),
            _card("wordweb"),
        )

        plan = planner.plan([SweepNote(1, chain, (meaning, typed, web))])

        assert plan.release == [typed.card_id]
        assert plan.lock == [web.card_id]


class TestHeldElsewhere:
    """ADR-107: a card another Omnia component holds suspended is adopted, never unsuspended."""

    def test_a_fresh_card_held_by_another_owner_counts_as_never_seen(self):
        held = _card("Synonym", suspended=True, held_elsewhere=True)

        assert held.never_seen
        assert not _card("Synonym", suspended=True).never_seen  # the user's

    def test_a_weak_words_held_card_is_adopted_by_marking_it(self, planner):
        held = _card("Synonym", suspended=True, held_elsewhere=True)

        plan = planner.plan([_note(WEAK, held)])

        assert plan.lock == [held.card_id]

    def test_a_release_keeps_a_card_another_owner_holds_suspended(self, planner):
        held = _card("Synonym", suspended=True, mark=Mark.LOCKED, held_elsewhere=True)

        plan = planner.plan([_note(STRONG, held)])

        assert plan.release == [held.card_id]
        assert plan.unsuspend == []

    def test_a_release_to_the_front_leaves_a_held_card_where_it_is(self):
        held = _card("Synonym", suspended=True, mark=Mark.LOCKED, held_elsewhere=True)

        plan = SweepPlanner(UnlockGate(), release_to_front=True).plan(
            [_note(STRONG, held)]
        )

        assert plan.front == []

    def test_a_clear_keeps_a_card_another_owner_holds_suspended(self, planner):
        stray = _card("Old", suspended=True, mark=Mark.LOCKED, held_elsewhere=True)

        plan = planner.plan([], [stray])

        assert plan.clear == [stray.card_id] and plan.unsuspend == []


class TestACardThatWaitsForASeries:
    """The whole conversation waits for every question card of its note."""

    _WHOLE = UnlockChain({"Whole": "Question *"})

    def _note(self, whole: SweepCard, *questions: CardMemory) -> SweepNote:
        cards = [_card(f"Question {n}", m) for n, m in enumerate(questions, 1)]
        return SweepNote(1, self._WHOLE, (whole, *cards))

    def test_it_opens_on_the_last_of_them(self, planner):
        whole = _card("Whole", suspended=True, mark=Mark.LOCKED)

        assert planner.plan([self._note(whole, STRONG, STRONG, WEAK)]).is_empty
        assert planner.plan([self._note(whole, STRONG, STRONG, NEW)]).is_empty
        plan = planner.plan([self._note(whole, STRONG, STRONG, STRONG)])
        assert plan.release == plan.unsuspend == [whole.card_id]

    def test_one_shaky_question_holds_it_back_for_the_day(self, planner):
        whole = _card("Whole", STUDIED, mark=Mark.UNLOCKED, due_today=True)

        plan = planner.plan([self._note(whole, STRONG, AFTER_BREAK, STRONG)])
        assert plan.bury == [whole.card_id]
        assert planner.plan([self._note(whole, STRONG, WEAK, STRONG)]).is_empty

    def test_a_question_the_learner_put_aside_is_not_waited_for(self, planner):
        whole = _card("Whole", suspended=True, mark=Mark.LOCKED)
        aside = _card("Question 3", NEW, suspended=True)

        def note(*others: SweepCard) -> SweepNote:
            return SweepNote(1, self._WHOLE, (whole, *others, aside))

        strong = _card("Question 1", STRONG), _card("Question 2", STRONG)
        plan = planner.plan([note(*strong)])
        assert plan.release == plan.unsuspend == [whole.card_id]
        assert planner.plan([note(strong[0], _card("Question 2", WEAK))]).is_empty

    @pytest.mark.parametrize(
        "state", [{"mark": Mark.LOCKED}, {"held_elsewhere": True}], ids=str
    )
    def test_a_question_omnia_holds_is_waited_for(self, planner, state):
        whole = _card("Whole", suspended=True, mark=Mark.LOCKED)
        held = _card("Question 2", NEW, suspended=True, **state)
        note = SweepNote(1, self._WHOLE, (whole, _card("Question 1", STRONG), held))

        assert planner.plan([note]).is_empty

    def test_a_note_put_aside_whole_stays_so(self, planner):
        whole = _card("Whole", suspended=True, mark=Mark.LOCKED)
        aside = [_card(f"Question {n}", STUDIED, suspended=True) for n in (1, 2)]

        assert planner.plan([SweepNote(1, self._WHOLE, (whole, *aside))]).is_empty
        # One card it waits for is no series: put aside, it still says no.
        word = _card("Typed", STUDIED, suspended=True)
        synonym = _card("Synonym", suspended=True, mark=Mark.LOCKED)
        assert planner.plan([SweepNote(1, _CHAIN, (word, synonym))]).is_empty

    def test_a_note_with_no_question_leaves_it_open(self, planner):
        assert planner.plan([self._note(_card("Whole"))]).is_empty

    def test_the_weakest_question_says_which_note_opens_first(self, planner):
        strong, mixed = _card("Whole"), _card("Whole")
        notes = [
            SweepNote(
                1,
                self._WHOLE,
                (
                    mixed,
                    _card(
                        "Question 1", CardMemory(CardState.REVIEW, Recall(90.0, 1.0))
                    ),
                    _card(
                        "Question 2", CardMemory(CardState.REVIEW, Recall(22.0, 1.0))
                    ),
                ),
                "IV",
            ),
            SweepNote(
                2,
                self._WHOLE,
                (strong, _card("Question 1", STRONG), _card("Question 2", STRONG)),
                "IV",
            ),
        ]

        plan = planner.plan(notes, budgets={"IV": 1})

        assert plan.release == [strong.card_id] and plan.lock == [mixed.card_id]
