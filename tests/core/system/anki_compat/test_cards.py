"""A card's scheduling facts, template and custom data (``core/system/anki_compat/cards``)."""

from __future__ import annotations

import sqlite3
import types

import pytest


class _Card:
    """The card attributes the memory/queue/custom-data helpers read."""

    def __init__(self, **attrs) -> None:
        self.id = 1
        self.type = 2
        self.queue = 2
        self.ivl = 10
        self.due = 100
        self.odid = 0
        self.odue = 0
        self.custom_data = ""
        self.memory_state = None
        self.decay = None
        self.last_review_time = None
        self.__dict__.update(attrs)


def _col(today: int = 100, **extra):

    return types.SimpleNamespace(sched=types.SimpleNamespace(today=today), **extra)


class TestCardMemoryHelpers:
    def test_stability_and_decay_come_from_the_memory_state(self):

        from omnia.core.system.anki_compat import card_decay, card_stability_days

        card = _Card(memory_state=types.SimpleNamespace(stability=12.5), decay=0.154)

        assert card_stability_days(card) == 12.5
        assert card_decay(card) == 0.154
        assert card_stability_days(_Card()) is None
        assert card_decay(_Card()) is None

    def test_elapsed_days_from_the_review_timestamp(self):
        from omnia.core.system.anki_compat import card_elapsed_days

        card = _Card(last_review_time=1_000_000)

        assert card_elapsed_days(card, _col(), now_secs=1_000_000 + 2.5 * 86_400) == 2.5

    def test_elapsed_days_from_due_minus_interval_without_a_timestamp(self):
        from omnia.core.system.anki_compat import card_elapsed_days

        assert card_elapsed_days(_Card(due=104, ivl=10), _col(today=100)) == 6.0
        # In a filtered deck the home due date is odue.
        filtered = _Card(due=-99_000, odid=5, odue=102, ivl=10)
        assert card_elapsed_days(filtered, _col(today=100)) == 8.0

    def test_elapsed_days_unknown_for_a_new_card(self):
        from omnia.core.system.anki_compat import card_elapsed_days

        assert card_elapsed_days(_Card(type=0, queue=0), _col()) is None

    def test_due_today(self):
        from omnia.core.system.anki_compat import card_due_today

        col = _col(today=100)
        assert card_due_today(_Card(queue=0), col)  # new
        assert card_due_today(_Card(queue=1), col)  # intraday learning
        assert card_due_today(_Card(queue=3, due=100), col)  # day learning, due today
        assert not card_due_today(_Card(queue=3, due=102), col)  # day learning, later
        assert card_due_today(_Card(queue=2, due=100), col)
        assert not card_due_today(_Card(queue=2, due=101), col)
        assert not card_due_today(_Card(queue=-1), col)  # suspended
        assert not card_due_today(_Card(queue=-3), col)  # buried

    def test_suspended_and_buried(self):
        from omnia.core.system.anki_compat import card_is_buried, card_is_suspended

        assert card_is_suspended(_Card(queue=-1))
        assert card_is_buried(_Card(queue=-2)) and card_is_buried(_Card(queue=-3))
        assert not card_is_suspended(_Card()) and not card_is_buried(_Card())


class TestCardCustomData:
    def test_reads_an_object_and_tolerates_anything_else(self):
        from omnia.core.system.anki_compat import card_custom_data

        assert card_custom_data(_Card(custom_data='{"a":1}')) == {"a": 1}
        assert card_custom_data(_Card(custom_data="")) == {}
        assert card_custom_data(_Card(custom_data="[1]")) == {}
        assert card_custom_data(_Card(custom_data="{broken")) == {}

    def test_writes_compactly_and_empties_to_an_empty_string(self):
        from omnia.core.system.anki_compat import set_card_custom_data

        card = _Card()
        assert set_card_custom_data(card, {"omwl": "locked", "v": 1})
        assert card.custom_data == '{"omwl":"locked","v":1}'
        assert set_card_custom_data(card, {})
        assert card.custom_data == ""

    def test_refuses_what_the_backend_would_reject(self):
        from omnia.core.system.anki_compat import (
            CUSTOM_DATA_MAX_BYTES,
            set_card_custom_data,
        )

        card = _Card(custom_data='{"keep":1}')

        assert not set_card_custom_data(card, {"x": "y" * CUSTOM_DATA_MAX_BYTES})
        assert card.custom_data == '{"keep":1}'


class _UndoCol:
    """Records the calls apply_card_changes makes, and the undo stack top."""

    def __init__(self, last_step: int = 0, step_goes: bool = False) -> None:

        self.calls: list = []
        self._step_goes = step_goes
        self._last = last_step
        self.sched = types.SimpleNamespace(
            suspend_cards=lambda ids: self.calls.append(("suspend", ids)),
            unsuspend_cards=lambda ids: self.calls.append(("unsuspend", ids)),
            bury_cards=lambda ids, manual: self.calls.append(("bury", ids, manual)),
            reposition_new_cards=lambda ids, **kw: self.calls.append(
                ("reposition", ids, kw)
            ),
            set_due_date=lambda ids, days: self.calls.append(("due", ids, days)),
        )

    def add_custom_undo_entry(self, name):
        self.calls.append(("entry", name))
        return 9

    def undo_status(self):

        return types.SimpleNamespace(last_step=self._last)

    def update_cards(self, cards):
        self.calls.append(("update", list(cards)))

    def merge_undo_entries(self, target):
        self.calls.append(("merge", target))
        if self._step_goes:
            from anki.errors import InvalidInput

            raise InvalidInput("target undo op not found")
        return "changes"


class TestApplyCardChanges:
    def test_one_named_step_with_card_saves_first(self):
        from omnia.core.system.anki_compat import apply_card_changes

        col = _UndoCol()

        result = apply_card_changes(
            col, undo_label="L", updated=["c"], suspend=[1], unsuspend=[2], bury=[3]
        )

        assert col.calls == [
            ("entry", "L"),
            ("update", ["c"]),
            ("suspend", [1]),
            ("unsuspend", [2]),
            ("bury", [3], True),  # manual bury: today only, schedule untouched
            ("merge", 9),
        ]
        assert result == "changes"

    def test_to_front_repositions_without_shifting_inside_the_same_step(self):
        from omnia.core.system.anki_compat import apply_card_changes

        col = _UndoCol()

        apply_card_changes(
            col, undo_label="L", unsuspend=[2], bury=[3], to_front=[2, 5]
        )

        assert col.calls == [
            ("entry", "L"),
            ("unsuspend", [2]),
            (
                "reposition",
                [2, 5],  # in the order given: that is the order they are studied in
                {
                    "starting_from": 0,
                    "step_size": 1,
                    "randomize": False,
                    "shift_existing": False,  # never rewrite every other new card
                },
            ),
            ("bury", [3], True),
            ("merge", 9),
        ]

    def test_to_front_alone_is_a_batch(self):
        from omnia.core.system.anki_compat import apply_card_changes

        col = _UndoCol()

        apply_card_changes(col, undo_label="L", to_front=[5])

        assert [call[0] for call in col.calls] == ["entry", "reposition", "merge"]

    def test_an_empty_batch_opens_no_undo_step(self):
        from anki.collection import OpChanges

        from omnia.core.system.anki_compat import apply_card_changes

        col = _UndoCol()

        assert isinstance(apply_card_changes(col, undo_label="L"), OpChanges)
        assert col.calls == []

    def test_join_step_merges_into_the_answer_still_on_top(self):
        from omnia.core.system.anki_compat import apply_card_changes

        col = _UndoCol(last_step=42)

        apply_card_changes(col, undo_label="L", bury=[3], join_step=42)

        assert ("entry", "L") not in col.calls
        assert col.calls[-1] == ("merge", 42)

    def test_join_step_no_longer_on_top_gets_its_own_named_step(self):
        # Something else happened since the answer: folding into IT would make that action's
        # undo take back Omnia's follow-up.
        from omnia.core.system.anki_compat import apply_card_changes

        col = _UndoCol(last_step=43)

        apply_card_changes(col, undo_label="L", bury=[3], join_step=42)

        assert col.calls[0] == ("entry", "L")
        assert col.calls[-1] == ("merge", 9)

    def test_no_join_step_opens_its_own(self):
        from omnia.core.system.anki_compat import apply_card_changes

        col = _UndoCol(last_step=42)

        apply_card_changes(col, undo_label="L", bury=[3])

        assert col.calls[0] == ("entry", "L")

    def test_undo_last_step(self):
        from omnia.core.system.anki_compat import undo_last_step

        assert undo_last_step(_UndoCol(last_step=17)) == 17

    def test_a_write_joins_the_last_step_or_opens_its_own(self):
        from omnia.core.system.anki_compat import join_last_step

        joined, alone = _UndoCol(last_step=42), _UndoCol(last_step=0)
        for col in (joined, alone):
            join_last_step(col, "L", lambda col=col: col.calls.append(("write",)))

        assert joined.calls == [("write",), ("merge", 42)]
        assert alone.calls[:2] == [("entry", "L"), ("write",)]
        assert alone.calls[2][0] == "merge"

    @pytest.mark.parametrize("last_step", [42, 0])
    def test_a_step_gone_by_then_leaves_the_write_and_tells_what_it_changed(
        self, last_step, caplog
    ):
        # Undone, folded into an earlier one by another job, or cleared by a raw write.
        from anki.collection import OpChanges

        from omnia.core.system.anki_compat import join_last_step

        col = _UndoCol(last_step=last_step, step_goes=True)
        caplog.set_level("INFO")

        assert join_last_step(col, "L", lambda: "note type saved") == "note type saved"
        assert isinstance(join_last_step(col, "L", lambda: None), OpChanges)
        assert caplog.records == []


class TestMergeIntoStep:
    def test_a_step_gone_by_then_says_that_anything_may_have_changed(self):
        # No caller loses its write to an error, and every open window draws itself again.
        from omnia.core.system.anki_compat import merge_into_step

        changes = merge_into_step(_UndoCol(last_step=7, step_goes=True), 7)

        assert changes.card and changes.note and changes.notetype and changes.deck
        assert changes.study_queues and changes.browser_table


class TestRescheduleAnsweredCard:
    def test_due_and_interval_move_and_join_the_answers_undo_step(self):
        from omnia.core.system.anki_compat import reschedule_answered_card

        col = _UndoCol(last_step=7)  # the answer's step, on top of the stack

        reschedule_answered_card(42, 12, col)

        # "N!" sets the interval too, so the next review grows from the shortened one.
        assert col.calls == [("due", [42], "12!"), ("merge", 7)]

    def test_nothing_to_join_when_the_stack_is_empty(self):
        from omnia.core.system.anki_compat import reschedule_answered_card

        col = _UndoCol(last_step=0)

        reschedule_answered_card(42, 0, col)

        assert col.calls == [("due", [42], "1!")]  # at least one day


class TestCardTemplateSources:
    def test_reads_the_front_and_back_source(self):

        from omnia.core.system.anki_compat import card_template_sources

        card = types.SimpleNamespace(
            template=lambda: {"qfmt": "{{type:Front}}", "afmt": "{{Back}}"}
        )
        assert card_template_sources(card) == ("{{type:Front}}", "{{Back}}")

    def test_an_unreadable_template_is_empty(self):

        from omnia.core.system.anki_compat import card_template_sources

        assert card_template_sources(object()) == ("", "")
        partial = types.SimpleNamespace(template=lambda: {"name": "Card 1"})
        assert card_template_sources(partial) == ("", "")


class TestAnswerButtonCount:
    def test_asks_the_scheduler(self, monkeypatch):

        from omnia.core.system import anki_compat

        sched = types.SimpleNamespace(answerButtons=lambda card: 3)
        window = types.SimpleNamespace(col=types.SimpleNamespace(sched=sched))
        monkeypatch.setattr(anki_compat, "main_window", lambda: window)
        assert anki_compat.answer_button_count(object()) == 3

    def test_falls_back_to_four_outside_a_review(self, monkeypatch):
        from omnia.core.system import anki_compat

        monkeypatch.setattr(anki_compat, "main_window", lambda: None)
        assert anki_compat.answer_button_count(object()) == 4


class TestCardHasTypingBox:
    """ADR-092: read from the rendered question, so a box added in memory counts."""

    def test_reads_the_rendered_question(self):
        from omnia.core.system.anki_compat import card_has_typing_box

        rendered = types.SimpleNamespace(question_text="<div>q</div>[[type:Word]]")
        card = types.SimpleNamespace(
            render_output=lambda: rendered, template=lambda: {"qfmt": "{{Front}}"}
        )
        assert card_has_typing_box(card)
        plain = types.SimpleNamespace(question_text="<div>q</div>")
        card = types.SimpleNamespace(
            render_output=lambda: plain, template=lambda: {"qfmt": "{{type:Word}}"}
        )
        assert not card_has_typing_box(card)

    def test_falls_back_to_the_source_when_it_cannot_render(self):
        from omnia.core.system.anki_compat import card_has_typing_box

        def broken():
            raise RuntimeError("no collection")

        card = types.SimpleNamespace(
            render_output=broken, template=lambda: {"qfmt": "{{type:Word}}", "afmt": ""}
        )
        assert card_has_typing_box(card)


class TestReviewerShows:
    def test_only_the_reviewers_own_card_object(self, monkeypatch):
        from omnia.core.system import anki_compat

        card = types.SimpleNamespace(id=1)
        window = types.SimpleNamespace(reviewer=types.SimpleNamespace(card=card))
        monkeypatch.setattr(anki_compat, "main_window", lambda: window)

        assert anki_compat.reviewer_shows(card)
        assert not anki_compat.reviewer_shows(types.SimpleNamespace(id=1))
        assert not anki_compat.reviewer_shows(None)


class TestCardRetrievability:
    """The chance of recall now, by the FSRS forgetting curve."""

    def _card(self, stability, days_ago, decay=None):
        import time

        return types.SimpleNamespace(
            memory_state=(
                types.SimpleNamespace(stability=stability) if stability else None
            ),
            last_review_time=time.time() - days_ago * 86_400,
            decay=decay,
            type=2,
        )

    def test_at_its_stability_a_card_is_recalled_nine_times_in_ten(self):
        from omnia.core.system import anki_compat

        assert anki_compat.card_retrievability(self._card(10.0, 10)) == pytest.approx(
            0.9, abs=1e-3
        )
        assert anki_compat.card_retrievability(
            self._card(10.0, 10, decay=0.154)
        ) == pytest.approx(0.9, abs=1e-3)
        assert anki_compat.card_retrievability(self._card(10.0, 0)) == pytest.approx(
            1.0
        )

    def test_none_without_a_memory_state(self):
        from omnia.core.system import anki_compat

        assert anki_compat.card_retrievability(self._card(0, 3)) is None


class TestCardAnswers:
    def test_the_answers_given_in_order_and_no_reschedule(self):
        from omnia.core.system.anki_compat import card_answers

        db = sqlite3.connect(":memory:")
        db.execute("create table revlog (id integer, cid integer, ease integer)")
        db.executemany(
            "insert into revlog values (?, ?, ?)",
            [(3, 7, 3), (1, 7, 1), (2, 8, 4), (4, 7, 0), (5, 7, 2)],
        )
        col = types.SimpleNamespace(
            db=types.SimpleNamespace(
                list=lambda sql, *args: [row[0] for row in db.execute(sql, args)]
            )
        )

        card = types.SimpleNamespace(id=7)
        assert card_answers(card, col) == (1, 3, 2)

    @pytest.mark.parametrize(
        ("state", "review"),
        # New, learning, its third review, and learning again after its second.
        [(0, 0), (1, 0), (2, 3), (3, 2)],
    )
    def test_which_review_it_is_is_counted_from_the_end_of_learning(
        self, state, review
    ):
        from omnia.core.system.anki_compat import card_reviews

        db = sqlite3.connect(":memory:")
        db.execute("create table revlog (cid integer, ease integer, type integer)")
        db.executemany(
            "insert into revlog values (?, ?, ?)",
            # Two reviews among learning, learning again, a filtered deck, a reschedule by hand
            # and another card's review.
            [
                (7, 3, 0),
                (7, 3, 1),
                (7, 1, 1),
                (7, 3, 2),
                (7, 3, 3),
                (7, 0, 4),
                (8, 3, 1),
            ],
        )
        col = types.SimpleNamespace(
            db=types.SimpleNamespace(
                scalar=lambda sql, *args: db.execute(sql, args).fetchone()[0]
            )
        )

        assert card_reviews(types.SimpleNamespace(id=7, type=state), col) == review
