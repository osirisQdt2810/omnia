"""Tests for the issue body's checklist (:class:`DebtLedger`)."""

from __future__ import annotations

from tech_debt.item import DebtItem
from tech_debt.ledger import DebtLedger


def item(title: str, path: str = "src/app/pool.py", pr: int = 7) -> DebtItem:
    return DebtItem(
        title, path, "3", "Minor", "coderabbit", "https://example.com/c", pr
    )


A, B, GONE = item("First."), item("Second."), item("Gone.", "src/app/gone.py")


class TestAdding:
    def test_a_new_ledger_gets_the_header_then_the_items(self):
        ledger = DebtLedger(DebtLedger.HEADER)
        assert ledger.add([A, B]) == [A, B]
        body = ledger.render()
        assert body.startswith(DebtLedger.MARKER + "\n")
        assert body.endswith(f"\n\n{A.render()}\n{B.render()}\n")

    def test_a_listed_id_is_never_added_again_open_or_ticked(self):
        ledger = DebtLedger(DebtLedger.HEADER)
        ledger.add([A])
        ledger.tick_fixed([(A.id, 9)])
        assert ledger.add([A, item("First.", pr=12), B, B]) == [B]
        assert ledger.render().count(f"td:{A.id}") == 1

    def test_new_items_follow_the_last_item_and_other_lines_are_kept(self):
        body = f"{DebtLedger.HEADER}\n{A.render()}\n\nA note a person added.\n"
        ledger = DebtLedger(body)
        ledger.add([B])
        assert ledger.render() == (
            f"{DebtLedger.HEADER}\n{A.render()}\n{B.render()}\n\nA note a person added.\n"
        )


class TestTicking:
    def test_fixes_lines_in_a_pr_body_are_read(self):
        body = f"Fixes td:{A.id}\n- fixes TD:{B.id}\nFixes td:{A.id}\nFixes td:xyz"
        assert DebtLedger.fixes(body) == [A.id, B.id]

    def test_a_fixed_item_is_ticked_once_with_its_pr(self):
        ledger = DebtLedger(DebtLedger.HEADER)
        ledger.add([A, B])
        assert ledger.tick_fixed([(A.id, 9), ("0000beef", 9)]) == [A.id]
        assert ledger.tick_fixed([(A.id, 10)]) == []
        line = next(l for l in ledger.render().splitlines() if A.id in l)
        assert line.startswith("- [x] **First.**")
        assert line.endswith(f"from #7 (fixed in #9) <!-- td:{A.id} -->")
        assert set(ledger.open_items()) == {B.id}

    def test_an_open_item_whose_file_is_gone_is_ticked_obsolete(self):
        ledger = DebtLedger(DebtLedger.HEADER)
        ledger.add([A, GONE])
        exists = {"src/app/pool.py": True, "src/app/gone.py": False}.__getitem__
        assert ledger.tick_obsolete(exists) == [GONE.id]
        assert ledger.tick_obsolete(exists) == []
        assert f"(obsolete: file removed) <!-- td:{GONE.id} -->" in ledger.render()

    def test_a_ticked_item_is_never_checked_for_its_file(self):
        ledger = DebtLedger(DebtLedger.HEADER)
        ledger.add([GONE])
        ledger.tick_fixed([(GONE.id, 9)])
        assert ledger.tick_obsolete(lambda path: False) == []


class TestReading:
    def test_open_lines_give_each_open_items_id_path_and_text(self):
        ledger = DebtLedger(DebtLedger.HEADER)
        ledger.add([A, GONE])
        ledger.tick_fixed([(A.id, 9)])
        ((item_id, path, text),) = ledger.open_lines()
        assert (item_id, path) == (GONE.id, "src/app/gone.py")
        assert text.startswith("**Gone.** — `src/app/gone.py:3` · Minor")
        assert ledger.open_items() == {GONE.id: "src/app/gone.py"}
