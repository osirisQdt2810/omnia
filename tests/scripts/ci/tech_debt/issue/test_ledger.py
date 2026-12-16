"""Tests for every item of the issue across its comments (:class:`DebtLedger`)."""

from __future__ import annotations

import json
from dataclasses import replace

import pytest
from tech_debt.collect import TechDebtExporter
from tech_debt.issue import DebtComment, DebtLedger
from tech_debt.item import DebtItem

from tests.scripts.ci.tech_debt.recorded import AUTHORS, recorded


def item(title: str, path: str = "src/app/pool.py", pr: int = 7) -> DebtItem:
    return DebtItem(
        title, path, "3", "Minor", "coderabbit", "https://example.com/c", pr
    )


def title(pr: int) -> str:
    return f"PR {pr}"


A, B, GONE = item("First."), item("Second."), item("Gone.", "src/app/gone.py")


def recorded_ledger() -> DebtLedger:
    return DebtLedger("", recorded("debt_comments"), AUTHORS)


def pr7_findings() -> list[DebtItem]:
    return TechDebtExporter(7).collect(
        recorded("threads"), recorded("reviews"), recorded("claude_comments")
    )


class TestAdding:
    def test_items_go_to_one_comment_per_pr(self):
        ledger = DebtLedger()
        assert ledger.add([A, item("Later.", pr=8), B], title) == [
            A,
            item("Later.", pr=8),
            B,
        ]
        first, second = ledger.comments()
        assert (first.pr, first.title, len(first.entries())) == (7, "PR 7", 2)
        assert (second.pr, len(second.entries())) == (8, 1)

    def test_an_id_open_anywhere_is_never_added_again(self):
        ledger = recorded_ledger()
        added = ledger.add(pr7_findings(), title)
        ids = {i.id for i in added}
        # Open in #5's comment and in #6's (the owner's, from the migration).
        assert "a33306c3" not in ids and "671dd101" not in ids
        # Only in a stranger's comment: not trusted, so added.
        assert "1e1501a4" in ids

    def test_new_items_join_their_prs_last_comment(self):
        ledger = recorded_ledger()
        ledger.add([item("More.", pr=6)], title)
        (six,) = [c for c in ledger.comments() if c.pr == 6]
        assert len(six.entries()) == 3 and six.title == "Token grace"


class TestTrust:
    @staticmethod
    def comment(login: str, association: str) -> dict:
        body = f"<!-- tech-debt-pr=8 -->\n### From #8 (T): 1 item\n\n{A.render()}\n"
        return {
            "id": 80,
            "user": {"login": login},
            "author_association": association,
            "body": body,
        }

    @pytest.mark.parametrize(
        ("login", "association", "read"),
        [
            ("github-actions[bot]", "NONE", True),
            ("owner", "OWNER", True),
            ("member", "MEMBER", True),
            ("helper", "COLLABORATOR", True),
            ("someone", "CONTRIBUTOR", False),
            ("someone", "NONE", False),
            ("someone", "", False),
        ],
    )
    def test_marker_comments_are_read_only_from_the_bot_or_trusted_people(
        self, login, association, read
    ):
        ledger = DebtLedger("", [self.comment(login, association)], AUTHORS)
        assert [e.id for e in ledger.entries()] == ([A.id] if read else [])

    def test_a_collaborators_item_is_ticked_in_their_comment(self):
        ledger = DebtLedger("", [self.comment("helper", "COLLABORATOR")], AUTHORS)
        assert ledger.tick_fixed([(A.id, 9)]) == [A.id]
        (comment,) = ledger.comments()
        assert comment.id == 80 and comment.changed


class TestRecurrence:
    def test_a_closed_finding_seen_on_a_newer_pr_comes_back_with_a_new_id(self):
        ledger = recorded_ledger()
        added = {i.recurs: i for i in ledger.add(pr7_findings(), title) if i.recurs}
        # Fixed in #6, and ticked by hand: both back as recurrences on #7.
        assert set(added) == {"d9369e27", "d4d9d8cc"}
        fixed, by_hand = added["d9369e27"], added["d4d9d8cc"]
        assert fixed.id not in {"d9369e27", "d4d9d8cc"} and fixed.pr == 7
        assert fixed.render().endswith(
            f"· from #7 · recurrence of td:d9369e27 (fixed in #6) <!-- td:{fixed.id} -->"
        )
        assert "recurrence of td:d4d9d8cc (ticked by hand)" in by_hand.render()
        # Once back and open, the finding is open: a later PR adds it no more.
        again = item("Apply `lane_depth` to warm-up jobs.", pr=9)
        assert ledger.add([again], title) == []

    def test_the_same_pr_or_an_older_one_never_makes_a_recurrence(self):
        ledger = recorded_ledger()
        five = [replace(i, pr=5) for i in pr7_findings() if i.id == "d9369e27"]
        assert ledger.add(five, title) == []
        ledger.add(pr7_findings(), title)
        assert ledger.add(pr7_findings(), title) == []  # a re-run on #7


class TestTicking:
    def test_fixes_lines_in_a_pr_body_are_read(self):
        body = f"Fixes td:{A.id}\n- fixes TD:{B.id}\nFixes td:{A.id}\nFixes td:xyz"
        assert DebtLedger.fixes(body) == [A.id, B.id]

    def test_a_fixed_item_is_ticked_once_in_whichever_comment_holds_it(self):
        ledger = recorded_ledger()
        assert ledger.tick_fixed([("671dd101", 9), ("0000beef", 9)]) == ["671dd101"]
        assert ledger.tick_fixed([("671dd101", 10)]) == []
        (six,) = [c for c in ledger.comments() if c.pr == 6]
        assert six.changed
        assert "from #6 (fixed in #9) <!-- td:671dd101 -->" in six.render()

    def test_a_hand_ticked_box_is_never_unticked_or_re_ticked(self):
        ledger = recorded_ledger()
        assert ledger.tick_fixed([("d4d9d8cc", 9)]) == []
        assert ledger.tick_obsolete(lambda path: False) == [
            "a33306c3",
            "671dd101",
            "12ea8f5b",
        ]
        five = ledger.comments()[0]
        hand = next(e for e in five.entries() if e.id == "d4d9d8cc")
        assert hand.done and hand.closed_by == "ticked by hand"

    def test_an_open_item_whose_file_is_gone_is_ticked_obsolete(self):
        ledger = recorded_ledger()
        exists = lambda path: path != "src/app/gone.py"  # noqa: E731
        assert ledger.tick_obsolete(exists) == ["12ea8f5b"]
        assert ledger.tick_obsolete(exists) == []
        assert "(obsolete: file removed) <!-- td:12ea8f5b -->" in (
            ledger.comments()[1].render()
        )


class TestTheSplit:
    def test_a_large_batch_spreads_over_comments_with_the_same_marker(self):
        node = recorded("long_finding")
        nodes = []
        for index in range(250):
            copy = json.loads(json.dumps(node))
            copy["path"] = f"src/app/queue_{index}.py"
            nodes.append(copy)
        items = TechDebtExporter(8).threads(nodes)
        ledger = DebtLedger()
        assert len(ledger.add(items, title)) == 250
        comments = ledger.comments()
        assert len(comments) == 2 and {c.pr for c in comments} == {8}
        assert all(len(c.render()) <= DebtComment.LIMIT for c in comments)
        assert sum(len(c.entries()) for c in comments) == 250
        assert all(c.render().startswith("<!-- tech-debt-pr=8 -->\n") for c in comments)


class TestTheMigration:
    def test_the_body_checklist_moves_into_per_pr_comments_with_its_ids(self):
        issue = recorded("legacy_issue")["issue"]
        ledger = DebtLedger(issue["body"], [], AUTHORS)
        before = [e.id for e in ledger.entries()]
        assert ledger.migrate(title) == 3
        three, four = ledger.comments()
        assert (three.pr, [e.id for e in three.entries()]) == (3, before[:2])
        assert (four.pr, [e.id for e in four.entries()]) == (4, before[2:])
        assert three.entries()[1].closed_by == "fixed in #4"
        assert ledger.migrate(title) == 0
        assert "<!-- td:" not in ledger.body()

    def test_open_body_items_count_before_the_migration(self):
        issue = recorded("legacy_issue")["issue"]
        ledger = DebtLedger(issue["body"], [], AUTHORS)
        open_one, *_ = [e for e in ledger.entries() if not e.done]
        assert open_one.id in ledger.open_items()

    def test_an_id_a_comment_already_holds_is_not_moved_twice(self):
        issue = recorded("legacy_issue")["issue"]
        first = DebtLedger(issue["body"], [], AUTHORS)
        first.migrate(title)
        posted = [
            {
                "id": 7 + n,
                "user": {"login": "example"},
                "author_association": "OWNER",
                "body": c.render(),
            }
            for n, c in enumerate(first.comments()[:1])
        ]
        # Cut short after posting #3's comment: run again on the old body.
        again = DebtLedger(issue["body"], posted, AUTHORS)
        assert again.migrate(title) == 1
        assert [c.pr for c in again.comments()] == [3, 4]


class TestTwoCopiesOfOneId:
    @staticmethod
    def ledger(first: str, second: str) -> DebtLedger:
        def comment(number: int, line: str) -> dict:
            return {
                "id": number,
                "user": {"login": "github-actions[bot]"},
                "body": f"<!-- tech-debt-pr=7 -->\n### From #7 (x): 1 items\n\n{line}\n",
            }

        return DebtLedger("", [comment(1, first), comment(2, second)], AUTHORS)

    @staticmethod
    def line(path: str) -> str:
        return (
            f"- [ ] **Same.** — `{path}:1` · Minor · coderabbit · [comment](u) · from #7"
            " <!-- td:deadbeef -->"
        )

    def test_a_fix_ticks_every_copy(self):
        ledger = self.ledger(self.line("a.py"), self.line("a.py"))
        assert ledger.tick_fixed([("deadbeef", 9)]) == ["deadbeef"]
        assert ledger.open_items() == {}

    def test_a_removed_file_ticks_only_the_copy_about_it(self):
        ledger = self.ledger(self.line("gone.py"), self.line("kept.py"))
        assert ledger.tick_obsolete(lambda path: path != "gone.py") == ["deadbeef"]
        assert ledger.open_items() == {"deadbeef": "kept.py"}
