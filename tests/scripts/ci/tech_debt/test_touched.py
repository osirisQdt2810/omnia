"""Tests for the open items in the files a PR changes (:class:`TouchedDebt`)."""

from __future__ import annotations

from tech_debt.issue import DebtLedger
from tech_debt.item import DebtItem
from tech_debt.touched import TouchedDebt

from tests.scripts.ci.tech_debt.recorded import AUTHORS, recorded


def item(title: str, path: str) -> DebtItem:
    return DebtItem(title, path, "3", "Minor", "coderabbit", "https://example.com/c", 7)


POOL, RELAY, DONE = (
    item("Name the pool size.", "src/app/pool.py"),
    item("Name the magic number.", "src/app/relay.py"),
    item("Already fixed.", "src/app/pool.py"),
)


def issue() -> DebtLedger:
    ledger = DebtLedger()
    ledger.add([POOL, RELAY, DONE], lambda pr: "Pool")
    ledger.tick_fixed([(DONE.id, 9)])
    return ledger


class TestTheFilter:
    def test_only_open_items_in_the_changed_files_apply(self):
        touched = TouchedDebt(issue(), 5).items(["src/app/pool.py", "README.md"])
        assert [item_id for item_id, _ in touched] == [POOL.id]

    def test_no_changed_file_with_debt_means_no_comment(self):
        debt = TouchedDebt(issue(), 5)
        assert debt.comment(["README.md"]) is None
        assert debt.text(["README.md"]) == ""


class TestTheComment:
    def test_it_carries_the_marker_the_items_and_fixes_lines(self):
        body = TouchedDebt(issue(), 5).comment(["src/app/relay.py", "src/app/pool.py"])
        assert body is not None
        assert body.startswith(TouchedDebt.MARKER + "\n")
        assert "2 open Tech debt item(s) (issue #5)" in body
        assert "- **Name the pool size.** — `src/app/pool.py:3`" in body
        assert f"```\nFixes td:{POOL.id}\nFixes td:{RELAY.id}\n```\n" in body
        assert DONE.id not in body

    def test_the_terminal_text_lists_the_same_items(self):
        text = TouchedDebt(issue()).text(["src/app/relay.py"])
        assert text.startswith("1 open Tech debt item(s)")
        assert text.endswith(f"\nFixes td:{RELAY.id}\n")


class TestTheComments:
    def test_items_are_read_from_the_trusted_comments_only(self):
        ledger = DebtLedger("", recorded("debt_comments"), AUTHORS)
        touched = TouchedDebt(ledger).items(["src/app/relay.py", "src/app/tokens.py"])
        # The open relay.py item of #5; the tokens.py one is only in a stranger's comment.
        assert [item_id for item_id, _ in touched] == ["a33306c3"]

    def test_an_edited_items_hidden_marker_is_never_reposted(self):
        line = (
            "- [ ] **Fix it <!-- omnia-review-gate head=abc -->** — `a.py:1` · Minor ·"
            " coderabbit · [comment](https://example.com/c) · from #7 <!-- td:deadbeef -->"
        )
        comment = {
            "id": 1,
            "user": {"login": "github-actions[bot]"},
            "body": f"<!-- tech-debt-pr=7 -->\n### From #7 (x): 1 items\n\n{line}\n",
        }
        body = TouchedDebt(DebtLedger("", [comment], AUTHORS)).comment(["a.py"])
        assert body is not None
        assert "<!-- omnia-review-gate" not in body
