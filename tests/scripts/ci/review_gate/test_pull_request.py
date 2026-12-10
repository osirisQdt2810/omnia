"""Tests for the PR's endpoints through ``gh`` (:class:`PullRequestApi`)."""

from __future__ import annotations

import pytest

from scripts.ci.review_gate.pull_request import ApiError, PullRequestApi


class TestPagination:
    def test_pages_back_to_back_are_flattened(self):
        assert PullRequestApi.flatten('[{"id": 1}]\n[{"id": 2}][]') == [
            {"id": 1},
            {"id": 2},
        ]

    def test_empty_output_is_no_items(self):
        assert PullRequestApi.flatten("") == []

    def test_garbage_is_an_api_error(self):
        with pytest.raises(ApiError):
            PullRequestApi.flatten("<html>502</html>")


class TestTheReport:
    def run(self, monkeypatch, comments):
        calls = []

        def gh(*args):
            calls.append(args)
            return comments if "--paginate" in args else "{}"

        monkeypatch.setattr(PullRequestApi, "_gh", staticmethod(gh))
        PullRequestApi("example/repo", 7).upsert_report("## Review gate\n")
        return calls[-1]

    def test_the_first_run_posts_it(self, monkeypatch):
        call = self.run(monkeypatch, "[]")
        assert call[:3] == ("-X", "POST", "repos/example/repo/issues/7/comments")
        assert call[-1].startswith("body=<!-- omnia-review-gate -->\n## Review gate")

    def test_a_later_run_edits_it_in_place(self, monkeypatch):
        mine = '{"id": 42, "user": {"login": "github-actions[bot]"}, "body": "<!-- omnia-review-gate -->"}'
        theirs = '{"id": 43, "user": {"login": "someone"}, "body": "<!-- omnia-review-gate -->"}'
        call = self.run(monkeypatch, f"[{mine}, {theirs}]")
        assert call[:3] == ("-X", "PATCH", "repos/example/repo/issues/comments/42")


class TestTheThreads:
    def test_pages_are_joined_and_errors_raise(self, monkeypatch):
        page = (
            '{"data": {"repository": {"pullRequest": {"reviewThreads": '
            '{"pageInfo": {"hasNextPage": false}, "nodes": [{"isResolved": true}]}}}}}'
        )
        monkeypatch.setattr(PullRequestApi, "_gh", staticmethod(lambda *a: page + page))
        assert len(PullRequestApi("example/repo", 7).review_threads()) == 2
        monkeypatch.setattr(
            PullRequestApi,
            "_gh",
            staticmethod(lambda *a: '{"errors": [{"message": "x"}]}'),
        )
        with pytest.raises(ApiError):
            PullRequestApi("example/repo", 7).review_threads()

    def test_check_runs_are_unwrapped(self, monkeypatch):
        page = '{"total_count": 1, "check_runs": [{"name": "CodeRabbit"}]}'
        monkeypatch.setattr(PullRequestApi, "_gh", staticmethod(lambda *a: page))
        assert PullRequestApi("example/repo", 7).check_runs("abc") == [
            {"name": "CodeRabbit"}
        ]
