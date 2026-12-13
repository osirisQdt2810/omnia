"""Tests for the repo's PRs and issue through ``gh`` (:class:`TechDebtApi`)."""

from __future__ import annotations

import json

from review_gate.pull_request import ApiError, PullRequestApi
from tech_debt.github import TechDebtApi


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
