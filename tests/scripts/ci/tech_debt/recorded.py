"""The API answers recorded as JSON in the tech-debt action's fixtures, and a fake repo
(:class:`FakeRepo`) that serves them in place of :class:`TechDebtApi`."""

from __future__ import annotations

import json
from typing import Any

from tests.conftest import REPO_ROOT

#: The recorded API answers, beside the action they test.
FIXTURES = REPO_ROOT / ".github" / "actions" / "tech-debt" / "fixtures"


def recorded(name: str) -> list[dict[str, Any]]:
    """Return one fixture: the threads, reviews or comments a PR's read returned."""
    return json.loads((FIXTURES / f"{name}.json").read_text(encoding="utf-8"))


class FakeRepo:
    """One repo: merged PRs with the recorded findings, its issue, and its files."""

    def __init__(self, gone: frozenset[str] = frozenset({"src/app/gone.py"})) -> None:
        self.pulls: dict[int, dict[str, Any]] = {
            7: {"number": 7, "merged_at": "2026-12-10T15:00:00Z", "body": ""}
        }
        self.issue: dict[str, Any] | None = None
        self.gone = gone
        self.writes: list[str] = []

    def pull(self, number: int) -> dict[str, Any]:
        return self.pulls[number]

    def sources(self, number: int) -> tuple[list[Any], list[Any], list[Any]]:
        if number != 7:
            return [], [], []
        return recorded("threads"), recorded("reviews"), recorded("claude_comments")

    def find_issue(self) -> dict[str, Any] | None:
        return self.issue

    def create_issue(self, body: str) -> dict[str, Any]:
        self.writes.append("create")
        self.issue = {"number": 1, "title": "Tech debt", "body": body}
        return self.issue

    def update_issue(self, number: int, body: str) -> None:
        self.writes.append("update")
        assert self.issue is not None and number == self.issue["number"]
        self.issue["body"] = body

    def exists(self, path: str, ref: str) -> bool:
        return path not in self.gone
