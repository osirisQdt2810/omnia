"""Tests for the repo's PRs and issue through ``gh`` (:class:`TechDebtApi`)."""

from __future__ import annotations

import json

from review_gate.pull_request import ApiError, PullRequestApi
from tech_debt.github import TechDebtApi

from tests.scripts.ci.tech_debt.recorded import recorded


def answer(monkeypatch, replies):
    calls = []

    def gh(*args):
        calls.append(args)
        reply = replies(args)
        if isinstance(reply, Exception):
            raise reply
        return reply

    monkeypatch.setattr(PullRequestApi, "_gh", staticmethod(gh))
    return calls


class TestTheIssue:
    def test_only_the_open_issue_titled_tech_debt_is_found(self, monkeypatch):
        issues = [
            {"number": 3, "title": "Tech debt", "pull_request": {}},
            {"number": 4, "title": "Tech debt later"},
            {"number": 5, "title": "Tech debt"},
        ]
        answer(monkeypatch, lambda args: json.dumps(issues))
        assert TechDebtApi("example/repo").find_issue()["number"] == 5

    def test_creating_it_labels_and_pins_it_and_survives_a_refused_pin(
        self, monkeypatch
    ):
        def replies(args):
            if args[0] == "graphql":
                return ApiError("Resource not accessible by integration")
            if args[2].endswith("/labels"):
                return ApiError('{"code":"already_exists"}')
            return json.dumps({"number": 1, "node_id": "I_1"})

        calls = answer(monkeypatch, replies)
        assert TechDebtApi("example/repo").create_issue("body")["number"] == 1
        post = calls[1]
        assert "title=Tech debt" in post and "labels[]=tech-debt" in post
        assert calls[2][0] == "graphql" and "id=I_1" in calls[2]


class TestFiles:
    def test_a_404_is_gone_and_any_other_error_counts_as_present(self, monkeypatch):
        api = TechDebtApi("example/repo")
        answer(monkeypatch, lambda args: ApiError("gh: Not Found (HTTP 404)"))
        assert api.exists("src/app gone.py", "main") is False
        calls = answer(monkeypatch, lambda args: ApiError("HTTP 502"))
        assert api.exists("src/app/pool.py", "main") is True
        assert calls[0][0] == "repos/example/repo/contents/src/app/pool.py?ref=main"


class TestPulls:
    def test_the_last_merged_prs_come_oldest_first(self, monkeypatch):
        pulls = [
            {"number": 9, "merged_at": "2026-12-03T00:00:00Z"},
            {"number": 8, "merged_at": None},
            {"number": 7, "merged_at": "2026-12-01T00:00:00Z"},
            {"number": 6, "merged_at": "2026-12-02T00:00:00Z"},
        ]
        answer(monkeypatch, lambda args: json.dumps(pulls))
        assert TechDebtApi("example/repo").merged_pulls(2) == [6, 9]


class TestChangedFiles:
    def test_a_renamed_file_counts_under_both_names(self, monkeypatch):
        files = [
            {"filename": "src/app/pool.py"},
            {"filename": "src/app/lane.py", "previous_filename": "src/app/old.py"},
        ]
        calls = answer(monkeypatch, lambda args: json.dumps(files))
        assert TechDebtApi("example/repo").changed_files(7) == [
            "src/app/pool.py",
            "src/app/lane.py",
            "src/app/old.py",
        ]
        assert calls[0] == (
            "--paginate",
            "repos/example/repo/pulls/7/files?per_page=100",
        )


class TestTheStickyComment:
    MARK = "<!-- tech-debt-touched -->"

    def comments(self, *bodies, author="github-actions[bot]"):
        return [
            {"id": 40 + i, "user": {"login": author}, "body": body}
            for i, body in enumerate(bodies)
        ]

    def run(self, monkeypatch, existing, body):
        def replies(args):
            if args[0] == "--paginate":
                return json.dumps(existing)
            return "{}"

        calls = answer(monkeypatch, replies)
        done = TechDebtApi("example/repo").sync_comment(7, self.MARK, body)
        return done, calls[1:]

    def test_it_is_posted_when_missing(self, monkeypatch):
        others = self.comments(f"{self.MARK}\nquoted", author="someone")
        done, writes = self.run(monkeypatch, others, f"{self.MARK}\nnew")
        assert done == "posted"
        assert writes == [
            (
                "-X",
                "POST",
                "repos/example/repo/issues/7/comments",
                "-f",
                f"body={self.MARK}\nnew",
            )
        ]

    def test_it_is_edited_in_place_and_left_alone_when_unchanged(self, monkeypatch):
        existing = self.comments("unrelated", f"{self.MARK}\nold")
        done, writes = self.run(monkeypatch, existing, f"{self.MARK}\nnew")
        assert done == "updated"
        assert writes == [
            (
                "-X",
                "PATCH",
                "repos/example/repo/issues/comments/41",
                "-f",
                f"body={self.MARK}\nnew",
            )
        ]
        done, writes = self.run(monkeypatch, existing, f"{self.MARK}\nold")
        assert (done, writes) == ("up to date", [])

    def test_it_is_deleted_when_nothing_applies(self, monkeypatch):
        existing = self.comments(f"{self.MARK}\nold")
        done, writes = self.run(monkeypatch, existing, None)
        assert done == "deleted"
        assert writes == [("-X", "DELETE", "repos/example/repo/issues/comments/40")]
        assert self.run(monkeypatch, [], None) == ("nothing to do", [])


class TestTheItemComments:
    def test_the_ledger_reads_the_issues_comments_from_its_trusted_authors(
        self, monkeypatch
    ):
        comments = recorded("debt_comments")

        def replies(args):
            if "issues?state=open" in args[-1]:
                return json.dumps([{"number": 1, "title": "Tech debt", "body": ""}])
            return json.dumps(comments)

        calls = answer(monkeypatch, replies)
        issue, ledger = TechDebtApi("example/repo").ledger()
        assert issue["number"] == 1
        assert calls[1] == (
            "--paginate",
            "repos/example/repo/issues/1/comments?per_page=100",
        )
        # The bot's and the owner's comments; never a stranger's.
        assert [c.pr for c in ledger.comments()] == [5, 6]
        assert TechDebtApi("example/repo").authors == {"github-actions[bot]", "example"}

    def test_no_issue_is_an_empty_ledger(self, monkeypatch):
        answer(monkeypatch, lambda args: "[]")
        issue, ledger = TechDebtApi("example/repo").ledger()
        assert issue is None and ledger.entries() == []

    def test_comments_are_posted_and_edited(self, monkeypatch):
        calls = answer(monkeypatch, lambda args: '{"id": 9, "html_url": "u"}')
        api = TechDebtApi("example/repo")
        assert api.post_comment(1, "body")["id"] == 9
        assert api.edit_comment(9, "new")["html_url"] == "u"
        assert calls == [
            ("-X", "POST", "repos/example/repo/issues/1/comments", "-f", "body=body"),
            ("-X", "PATCH", "repos/example/repo/issues/comments/9", "-f", "body=new"),
        ]
