"""The API answers recorded as JSON in the tech-debt action's fixtures, and a fake repo
(:class:`FakeRepo`) that serves them in place of :class:`TechDebtApi`."""

from __future__ import annotations

import json
from typing import Any

from tech_debt.issue import DebtLedger

from tests.conftest import REPO_ROOT

#: The recorded API answers, beside the action they test.
FIXTURES = REPO_ROOT / ".github" / "actions" / "tech-debt" / "fixtures"
#: The bot whose item comments the ledger reads (people are trusted by association).
AUTHORS = frozenset({"github-actions[bot]"})


def recorded(name: str) -> Any:
    """Return one fixture: the threads, reviews or comments a read returned."""
    return json.loads((FIXTURES / f"{name}.json").read_text(encoding="utf-8"))


class FakeRepo:
    """One repo: merged PRs with the recorded findings, its issue and its comments, and its
    files."""

    def __init__(self, gone: frozenset[str] = frozenset({"src/app/gone.py"})) -> None:
        self.pulls: dict[int, dict[str, Any]] = {
            7: {
                "number": 7,
                "title": "Warm-up lanes",
                "merged_at": "2026-12-10T15:00:00Z",
                "body": "",
            }
        }
        self.issue: dict[str, Any] | None = None
        self.comments: list[dict[str, Any]] = []
        self.gone = gone
        self.writes: list[str] = []
        self.authors = AUTHORS
        #: Who posts this run's comments (``author_association`` NONE: not a trusted one).
        self.poster = "github-actions[bot]"

    def pull(self, number: int) -> dict[str, Any]:
        return self.pulls[number]

    def sources(self, number: int) -> tuple[list[Any], list[Any], list[Any]]:
        if number != 7:
            return [], [], []
        return recorded("threads"), recorded("reviews"), recorded("claude_comments")

    def ledger(self) -> tuple[dict[str, Any] | None, DebtLedger]:
        if self.issue is None:
            return None, DebtLedger()
        return self.issue, DebtLedger(self.issue["body"], self.comments, AUTHORS)

    def create_issue(self, body: str) -> dict[str, Any]:
        self.writes.append("create")
        self.issue = {"number": 1, "title": "Tech debt", "body": body}
        return self.issue

    def update_issue(self, number: int, body: str) -> None:
        self.writes.append("update")
        assert self.issue is not None and number == self.issue["number"]
        self.issue["body"] = body

    def post_comment(self, number: int, body: str) -> dict[str, Any]:
        self.writes.append("post")
        assert len(body) <= 65_536
        comment_id = 900 + len(self.comments)
        comment = {
            "id": comment_id,
            "html_url": f"https://github.com/example/repo/issues/1#issuecomment-{comment_id}",
            "user": {"login": self.poster},
            "author_association": "NONE",
            "body": body,
        }
        self.comments.append(comment)
        return dict(comment)

    def comment(self, comment_id: int) -> dict[str, Any]:
        (comment,) = [c for c in self.comments if c["id"] == comment_id]
        return dict(comment)

    def edit_comment(self, comment_id: int, body: str) -> dict[str, Any]:
        self.writes.append("edit")
        assert len(body) <= 65_536
        (comment,) = [c for c in self.comments if c["id"] == comment_id]
        comment["body"] = body
        return dict(comment)

    def exists(self, path: str, ref: str) -> bool:
        return path not in self.gone

    def bodies(self) -> list[str]:
        """Return every comment's body (the items), in order."""
        return [c["body"] for c in self.comments]
