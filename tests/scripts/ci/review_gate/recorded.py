"""A PR's API answers recorded as JSON beside the tests (:class:`RecordedPullRequest`)."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

#: Before every recorded comment: a notice written after this is "recent".
SINCE = datetime(2026, 12, 10, 15, 0, tzinfo=timezone.utc)


class RecordedPullRequest:
    """One fixture: the head commit and the reviews, inline and issue comments the API returned.

    What the gate posts is kept in :attr:`posted` and shows up in later reads.
    """

    def __init__(self, name: str) -> None:
        path = Path(__file__).with_name(f"{name}.json")
        self.data: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
        self.head: str = self.data["head"]
        self.calls = 0
        self.posted: list[str] = []

    def reviews(self) -> list[dict[str, Any]]:
        self.calls += 1
        return self.data["reviews"]

    def review_comments(self) -> list[dict[str, Any]]:
        return self.data["review_comments"]

    def issue_comments(self) -> list[dict[str, Any]]:
        mine = [
            {"user": {"login": "github-actions[bot]"}, "body": body}
            for body in self.posted
        ]
        return self.data["issue_comments"] + mine

    def post_comment(self, body: str) -> None:
        self.posted.append(body)
