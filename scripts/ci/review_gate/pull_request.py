"""One PR through the ``gh`` CLI (:class:`PullRequestApi`): what the gate reads and posts.

``gh`` authenticates with ``GH_TOKEN`` (the workflow's ``GITHUB_TOKEN``). The gate's report is
ONE issue comment per PR, found by :attr:`PullRequestApi.MARKER` and edited in place.
"""

from __future__ import annotations

import json
import subprocess
from typing import Any

Item = dict[str, Any]


class ApiError(Exception):
    """A GitHub API call failed."""


class PullRequestApi:
    """The GitHub REST endpoints of one PR the gate needs."""

    MARKER = "<!-- omnia-review-gate -->"
    AUTHOR = "github-actions[bot]"

    def __init__(self, repo: str, number: int) -> None:
        self._repo = repo
        self._number = number

    def reviews(self) -> list[Item]:
        """Return the PR's reviews."""
        return self._list(f"pulls/{self._number}/reviews")

    def review_comments(self) -> list[Item]:
        """Return the PR's inline review comments."""
        return self._list(f"pulls/{self._number}/comments")

    def issue_comments(self) -> list[Item]:
        """Return the PR's conversation comments."""
        return self._list(f"issues/{self._number}/comments")

    def post_comment(self, body: str) -> None:
        """Post a conversation comment on the PR."""
        path = f"repos/{self._repo}/issues/{self._number}/comments"
        self._gh("-X", "POST", path, "-f", f"body={body}")

    def upsert_report(self, body: str) -> None:
        """Post the gate's report, or edit the one an earlier run posted."""
        body = f"{self.MARKER}\n{body}"
        existing = [
            c
            for c in self.issue_comments()
            if (c.get("user") or {}).get("login") == self.AUTHOR
            and self.MARKER in (c.get("body") or "")
        ]
        if existing:
            path = f"repos/{self._repo}/issues/comments/{existing[-1]['id']}"
            self._gh("-X", "PATCH", path, "-f", f"body={body}")
        else:
            self.post_comment(body)

    def _list(self, path: str) -> list[Item]:
        return self.flatten(self._gh("--paginate", f"repos/{self._repo}/{path}"))

    @staticmethod
    def flatten(text: str) -> list[Item]:
        """Return the items of ``gh api --paginate`` output: one JSON array per page."""
        decoder = json.JSONDecoder()
        items: list[Item] = []
        index = 0
        text = text.strip()
        try:
            while index < len(text):
                value: Any
                value, index = decoder.raw_decode(text, index)
                items.extend(value if isinstance(value, list) else [value])
                while index < len(text) and text[index].isspace():
                    index += 1
        except json.JSONDecodeError as error:
            raise ApiError(f"unreadable API output: {error}") from error
        return items

    @staticmethod
    def _gh(*args: str) -> str:
        try:
            done = subprocess.run(
                ["gh", "api", *args],
                capture_output=True,
                text=True,
                encoding="utf-8",
                check=False,
                timeout=60,
            )
        except (OSError, subprocess.TimeoutExpired) as error:
            raise ApiError(str(error)) from error
        if done.returncode != 0:
            raise ApiError(
                (done.stderr or done.stdout).strip()[:300] or "gh api failed"
            )
        return done.stdout
