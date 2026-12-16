"""Tests for the PR's endpoints through ``gh`` (:class:`PullRequestApi`)."""

from __future__ import annotations

import json

import pytest
from review_gate.pull_request import ApiError, PullRequestApi

from tests.scripts.ci.review_gate.recorded import FIXTURES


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
    """One report per head: post on a new head, edit on a re-run, minimise the older ones."""

    HEAD = "4f2c9a1e8b7d6c5f4e3d2c1b0a9f8e7d6c5b4a39"

    @staticmethod
    def recorded(name):
        return json.loads((FIXTURES / f"{name}.json").read_text(encoding="utf-8"))

    def run(
        self, monkeypatch, comments, minimize="minimized", head=HEAD, fail=(), live=""
    ):
        calls = []
        answers = self.recorded("minimize_comment")

        def gh(*args):
            if args[-1] == "repos/example/repo/pulls/7":
                return json.dumps({"head": {"sha": live or head}})
            calls.append(args)
            if any(word in args for word in fail):
                raise ApiError("HTTP 502")
            if "--paginate" in args:
                return json.dumps(comments)
            if args[0] == "graphql":
                return json.dumps(answers[minimize])
            return "{}"

        monkeypatch.setattr(PullRequestApi, "_gh", staticmethod(gh))
        PullRequestApi("example/repo", 7).publish_report("## Review gate\n", head)
        return calls[1:]

    def test_a_new_head_gets_a_new_comment_and_older_ones_are_minimised(
        self, monkeypatch
    ):
        comments = self.recorded("gate_comments")["issue_comments"]
        new_head = "9" * 40
        writes = self.run(monkeypatch, comments, head=new_head)
        post, *minimised = writes
        assert post[:3] == ("-X", "POST", "repos/example/repo/issues/7/comments")
        assert post[-1].startswith(
            f"body=<!-- omnia-review-gate head={new_head} -->\n## Review gate"
        )
        # The old sticky comment (no head in its marker) and both earlier heads; never
        # someone else's comment or the Tech debt one.
        assert [call[-1] for call in minimised] == [
            "id=IC_kwDOsticky101",
            "id=IC_kwDOolder102",
            "id=IC_kwDOcurrent104",
        ]
        assert all("classifier: OUTDATED" in call[2] for call in minimised)

    def test_a_re_run_on_the_same_head_edits_its_comment(self, monkeypatch):
        comments = self.recorded("gate_comments")["issue_comments"]
        edit, *minimised = self.run(monkeypatch, comments)
        assert edit[:3] == ("-X", "PATCH", "repos/example/repo/issues/comments/104")
        assert [call[-1] for call in minimised] == [
            "id=IC_kwDOsticky101",
            "id=IC_kwDOolder102",
        ]

    def test_the_first_run_posts_and_minimises_nothing(self, monkeypatch):
        (post,) = self.run(monkeypatch, [])
        assert post[:3] == ("-X", "POST", "repos/example/repo/issues/7/comments")

    def test_a_refused_minimise_is_only_a_warning(self, monkeypatch, capsys):
        comments = self.recorded("gate_comments")["issue_comments"]
        writes = self.run(monkeypatch, comments, "refused", head="9" * 40)
        assert len(writes) == 4  # the post, then all three minimise calls still tried
        out = capsys.readouterr().out
        assert out.count("::warning::could not minimise gate comment") == 3

    def test_a_refused_post_leaves_the_older_reports_visible(self, monkeypatch, capsys):
        comments = self.recorded("gate_comments")["issue_comments"]
        writes = self.run(monkeypatch, comments, head="9" * 40, fail=("POST",))
        assert len(writes) == 1  # the post only: nothing minimised
        out = capsys.readouterr().out
        assert "::warning::could not post the gate comment: HTTP 502" in out

    def test_a_superseded_heads_run_hides_no_report(self, monkeypatch, capsys):
        comments = self.recorded("gate_comments")["issue_comments"]
        writes = self.run(monkeypatch, comments, head="9" * 40, live="8" * 40)
        assert len(writes) == 1  # its own report, and nothing minimised
        assert "is no longer the PR's head" in capsys.readouterr().out

    def test_an_unreadable_comment_list_posts_nothing(self, monkeypatch, capsys):
        assert self.run(monkeypatch, [], fail=("--paginate",)) == []
        assert "::warning::could not read the PR's comments" in capsys.readouterr().out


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

    def test_a_thread_past_100_comments_is_read_whole(self, monkeypatch):
        first = [{"body": f"c{n}"} for n in range(100)]
        threads = {
            "data": {
                "repository": {
                    "pullRequest": {
                        "reviewThreads": {
                            "nodes": [
                                {
                                    "id": "T1",
                                    "comments": {"totalCount": 101, "nodes": first},
                                }
                            ]
                        }
                    }
                }
            }
        }
        rest = {"data": {"node": {"comments": {"nodes": [*first, {"body": "c100"}]}}}}

        def gh(*args, stdin=None):
            return json.dumps(rest if "id=T1" in args else threads)

        monkeypatch.setattr(PullRequestApi, "_gh", staticmethod(gh))
        (thread,) = PullRequestApi("example/repo", 7).review_threads()
        assert len(thread["comments"]["nodes"]) == 101
        assert thread["comments"]["nodes"][-1] == {"body": "c100"}

    def test_check_runs_are_unwrapped(self, monkeypatch):
        page = '{"total_count": 1, "check_runs": [{"name": "CodeRabbit"}]}'
        monkeypatch.setattr(PullRequestApi, "_gh", staticmethod(lambda *a: page))
        assert PullRequestApi("example/repo", 7).check_runs("abc") == [
            {"name": "CodeRabbit"}
        ]


class TestAdjudicationEndpoints:
    def test_compare_files_are_joined_and_a_force_push_is_none(self, monkeypatch):
        page = {"status": "ahead", "files": [{"filename": "a.py", "patch": "@@"}]}
        monkeypatch.setattr(
            PullRequestApi, "_gh", staticmethod(lambda *a: json.dumps(page))
        )
        api = PullRequestApi("example/repo", 7)
        assert api.compare_files("b" * 40, "a" * 40) == page["files"]
        assert api.changed_since("b" * 40, "a" * 40) == {"a.py"}
        page["status"] = "diverged"
        assert api.compare_files("b" * 40, "a" * 40) is None

    def test_a_thread_reply_is_one_mutation_and_errors_raise(self, monkeypatch):
        calls = []

        def gh(*args):
            calls.append(args)
            return json.dumps({"data": {}})

        monkeypatch.setattr(PullRequestApi, "_gh", staticmethod(gh))
        PullRequestApi("example/repo", 7).reply_to_thread("PRRT_1", "Verdict.")
        assert calls[0][0] == "graphql" and "id=PRRT_1" in calls[0]
        assert "body=Verdict." in calls[0]
        monkeypatch.setattr(
            PullRequestApi,
            "_gh",
            staticmethod(lambda *a: json.dumps({"errors": [{"message": "no"}]})),
        )
        with pytest.raises(ApiError):
            PullRequestApi("example/repo", 7).reply_to_thread("PRRT_1", "Verdict.")


class TestFileText:
    @staticmethod
    def api(monkeypatch, message):
        def gh(*args, stdin=None):
            raise ApiError(message)

        monkeypatch.setattr(PullRequestApi, "_gh", staticmethod(gh))
        return PullRequestApi("o/r", 1)

    def test_a_missing_path_is_none(self, monkeypatch):
        assert (
            self.api(monkeypatch, "gh: Not Found (HTTP 404)").file_text("a", "b")
            is None
        )

    def test_a_missing_ref_is_an_error_not_a_deleted_file(self, monkeypatch):
        api = self.api(monkeypatch, "gh: No commit found for the ref abc (HTTP 404)")
        with pytest.raises(ApiError):
            api.file_text("a", "abc")


class TestWorkflowCommands:
    def test_a_file_name_cannot_start_a_command_of_its_own(self):
        from review_gate.findings.files import HeadFiles

        assert HeadFiles.command_text("a%\r\n::error::x") == "a%25%0D%0A::error::x"
