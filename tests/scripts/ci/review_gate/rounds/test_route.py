"""Tests for which comment events start a review round (:class:`RoundRouter`)."""

from __future__ import annotations

from review_gate.rounds.route import (
    ADJUDICATE,
    IGNORE,
    MERGE,
    REPLIES,
    REVIEW,
    RoundRouter,
)

from tests.conftest import REPO_ROOT


def review_reply(**comment) -> dict:
    return {
        "action": "created",
        "pull_request": {"number": 7},
        "comment": {
            "id": 11,
            "in_reply_to_id": 10,
            "body": "False positive: the name is validated upstream.",
            "author_association": "OWNER",
            "user": {"login": "maintainer", "type": "User"},
            **comment,
        },
    }


def issue_comment(body: str, pr: bool = True, **comment) -> dict:
    issue = {"number": 7, **({"pull_request": {"url": "u"}} if pr else {})}
    return {
        "action": "created",
        "issue": issue,
        "comment": {
            "id": 12,
            "body": body,
            "author_association": "COLLABORATOR",
            "user": {"login": "maintainer", "type": "User"},
            **comment,
        },
    }


class TestThreadReplies:
    def test_a_trusted_reply_asks_for_adjudication(self):
        route = RoundRouter.route("pull_request_review_comment", review_reply())
        assert (route.action, route.pr, route.comment_id) == (REPLIES, 7, 11)

    def test_a_new_review_comment_is_not_a_reply(self):
        route = RoundRouter.route(
            "pull_request_review_comment", review_reply(in_reply_to_id=None)
        )
        assert route.action == IGNORE

    def test_an_untrusted_author_is_ignored(self):
        payload = review_reply(author_association="NONE")
        assert (
            RoundRouter.route("pull_request_review_comment", payload).action == IGNORE
        )

    def test_an_edit_is_ignored(self):
        payload = {**review_reply(), "action": "edited"}
        assert (
            RoundRouter.route("pull_request_review_comment", payload).action == IGNORE
        )


class TestTheLoopGuard:
    def test_the_gates_own_reply_never_starts_a_round(self):
        bot = {"login": "github-actions[bot]", "type": "Bot"}
        route = RoundRouter.route(
            "pull_request_review_comment",
            review_reply(user=bot, author_association="NONE"),
        )
        assert route.action == IGNORE and "bot" in route.why

    def test_a_known_bot_without_the_suffix_is_a_bot(self):
        assert RoundRouter.is_bot({"login": "cubic-dev-ai", "type": "User"})
        assert RoundRouter.is_bot({"login": "renovate-bot", "type": "User"})
        assert not RoundRouter.is_bot({"login": "maintainer", "type": "User"})

    def test_a_bot_with_a_trusted_association_is_still_ignored(self):
        bot = {"login": "coderabbitai[bot]", "type": "User"}
        payload = issue_comment("/review", user=bot)
        assert RoundRouter.route("issue_comment", payload).action == IGNORE


class TestCommands:
    def test_review_and_adjudicate_are_routed(self):
        assert RoundRouter.route("issue_comment", issue_comment("/review")).action == (
            REVIEW
        )
        route = RoundRouter.route("issue_comment", issue_comment(" /Adjudicate please"))
        assert (route.action, route.pr, route.comment_id) == (ADJUDICATE, 7, 12)

    def test_other_comments_and_issues_are_ignored(self):
        assert (
            RoundRouter.route("issue_comment", issue_comment("LGTM")).action == IGNORE
        )
        assert RoundRouter.route(
            "issue_comment", issue_comment("see /review")
        ).action == (IGNORE)
        payload = issue_comment("/review", pr=False)
        assert RoundRouter.route("issue_comment", payload).action == IGNORE

    def test_an_untrusted_command_is_ignored(self):
        payload = issue_comment("/review", author_association="CONTRIBUTOR")
        assert RoundRouter.route("issue_comment", payload).action == IGNORE

    def test_the_newest_trusted_review_command_is_found(self):
        comments = [
            {
                **issue_comment("/review")["comment"],
                "created_at": "2026-12-14T10:00:00Z",
            },
            {
                **issue_comment("/review", author_association="NONE")["comment"],
                "created_at": "2026-12-14T11:00:00Z",
            },
            {
                **issue_comment("/review")["comment"],
                "created_at": "2026-12-14T10:30:00Z",
            },
            {
                **issue_comment("/adjudicate")["comment"],
                "created_at": "2026-12-14T12:00Z",
            },
        ]
        assert RoundRouter.latest(comments, REVIEW) == "2026-12-14T10:30:00Z"
        assert RoundRouter.latest([], REVIEW) == ""


class TestTheLabel:
    def test_the_automerge_label_reruns_the_merge(self):
        payload = {
            "action": "labeled",
            "label": {"name": "automerge"},
            "pull_request": {"number": 7},
        }
        route = RoundRouter.route("pull_request", payload)
        assert (route.action, route.pr) == (MERGE, 7)

    def test_any_other_label_or_action_is_ignored(self):
        other = {"action": "labeled", "label": {"name": "docs"}, "pull_request": {}}
        assert RoundRouter.route("pull_request", other).action == IGNORE
        opened = {"action": "opened", "pull_request": {"number": 7}}
        assert RoundRouter.route("pull_request", opened).action == IGNORE


class TestTheWorkflows:
    """The workflow files route events the way the router expects."""

    @staticmethod
    def text(name: str) -> str:
        return (REPO_ROOT / ".github" / "workflows" / name).read_text(encoding="utf-8")

    def test_the_pipeline_never_starts_on_a_label(self):
        pipeline = self.text("pr-pipeline.yml")
        assert "types: [opened, synchronize, reopened, ready_for_review]" in pipeline

    def test_only_a_new_push_cancels_a_pipeline_run(self):
        pipeline = self.text("pr-pipeline.yml")
        assert (
            "cancel-in-progress: ${{ github.event.action == 'synchronize' }}"
            in pipeline
        )

    def test_rounds_run_per_pr_queued_and_never_for_a_bot(self):
        rounds = self.text("review-rounds.yml")
        for trigger in ("pull_request_review_comment:", "issue_comment:", "[labeled]"):
            assert trigger in rounds
        assert "group: review-rounds-${{ github.event.pull_request.number" in rounds
        assert "cancel-in-progress: false" in rounds
        assert "github.event.sender.type != 'Bot'" in rounds


class TestTimestamps:
    def test_times_compare_as_times_not_strings(self):
        comments = [
            {
                **issue_comment("/review")["comment"],
                "created_at": "2026-12-14T10:00:00.5+02:00",
            },
            {
                **issue_comment("/review")["comment"],
                "created_at": "2026-12-14T09:00:00Z",
            },
        ]
        # 10:00:00.5+02:00 is 08:00 UTC: earlier than 09:00Z although it sorts later.
        assert RoundRouter.latest(comments, REVIEW) == "2026-12-14T09:00:00Z"

    def test_an_unreadable_time_is_the_earliest(self):
        assert RoundRouter.moment("") < RoundRouter.moment("2000-01-01T00:00:00Z")
