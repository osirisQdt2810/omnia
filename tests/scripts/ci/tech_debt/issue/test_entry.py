"""Tests for one checklist line read back (:class:`DebtEntry`)."""

from __future__ import annotations

from tech_debt.issue import DebtEntry
from tech_debt.item import DebtItem

ITEM = DebtItem("Name it.", "src/app/pool.py", "3", "Minor", "coderabbit", "u", 7)


class TestReading:
    def test_an_item_line_gives_its_id_file_and_pr(self):
        entry = DebtEntry.parse(ITEM.render())
        assert entry is not None
        assert (entry.id, entry.done, entry.path, entry.pr) == (
            ITEM.id,
            False,
            "src/app/pool.py",
            7,
        )
        assert entry.family == ITEM.id
        assert entry.text.startswith("**Name it.** — `src/app/pool.py:3`")

    def test_other_lines_are_no_entry(self):
        assert DebtEntry.parse("### From #7 (Pool): 1 item") is None
        assert DebtEntry.parse("- [ ] a box without an id") is None


class TestClosing:
    def test_a_ticked_line_says_why_it_closed(self):
        entry = DebtEntry.parse(ITEM.render())
        fixed = DebtEntry.parse(entry.ticked("(fixed in #9)"))
        assert fixed.done and fixed.closed_by == "fixed in #9"
        gone = DebtEntry.parse(entry.ticked("(obsolete: file removed)"))
        assert gone.closed_by == "obsolete: file removed"
        by_hand = DebtEntry.parse(ITEM.render().replace("- [ ]", "- [X]"))
        assert by_hand.done and by_hand.closed_by == "ticked by hand"

    def test_a_recurrence_belongs_to_its_first_items_family(self):
        again = DebtItem(
            "Name it.", "src/app/pool.py", "3", "Minor", "coderabbit", "u", 12
        ).recurrence("fixed in #9")
        entry = DebtEntry.parse(again.render())
        assert entry.family == ITEM.id and entry.id == again.id != ITEM.id
        # Its own note "(fixed in #9)" is not why IT closed.
        assert DebtEntry.parse(again.render().replace("- [ ]", "- [x]")).closed_by == (
            "ticked by hand"
        )
        ticked = DebtEntry.parse(entry.ticked("(fixed in #14)"))
        assert ticked.closed_by == "fixed in #14"
