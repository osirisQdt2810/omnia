"""A PR's API answers recorded as JSON in the action's fixtures (:class:`RecordedPullRequest`)."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any

from tests.conftest import REPO_ROOT

#: The recorded API answers, beside the action they test.
FIXTURES = REPO_ROOT / ".github" / "actions" / "review-gate" / "fixtures"
#: Before every recorded comment: a notice written after this is "recent".
SINCE = datetime(2026, 12, 10, 15, 0, tzinfo=timezone.utc)


class RecordedPullRequest:
    """One fixture: the head commit and what the check-run, review, comment and thread reads
    returned."""

    def __init__(self, name: str) -> None:
        path = FIXTURES / f"{name}.json"
        self.data: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
        self.head: str = self.data["head"]
        self.calls = 0

    def check_runs(self, sha: str) -> list[dict[str, Any]]:
        self.calls += 1
        return self.data["check_runs"]

    def reviews(self) -> list[dict[str, Any]]:
        return self.data["reviews"]

    def issue_comments(self) -> list[dict[str, Any]]:
        return self.data["issue_comments"]

    def review_threads(self) -> list[dict[str, Any]]:
        return self.data["review_threads"]

    def reading_args(self) -> tuple[Any, ...]:
        """Return the reads, in :class:`CodeRabbitReading`'s argument order."""
        return (
            self.head,
            self.check_runs(self.head),
            self.reviews(),
            self.issue_comments(),
            self.review_threads(),
        )
