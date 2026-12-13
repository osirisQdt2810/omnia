"""One PR through the ``gh`` CLI (:class:`PullRequestApi`): what the gate reads and posts.

``gh`` authenticates with ``GH_TOKEN`` (the workflow's ``GITHUB_TOKEN``). Review threads come
from GraphQL (REST has no "resolved"), the rest from REST. The gate posts nothing but its
report: ONE issue comment per PR, found by :attr:`PullRequestApi.MARKER` and edited in place.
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

    THREADS = """
query($owner: String!, $name: String!, $number: Int!, $endCursor: String) {
  repository(owner: $owner, name: $name) {
    pullRequest(number: $number) {
      reviewThreads(first: 100, after: $endCursor) {
        pageInfo { hasNextPage endCursor }
        nodes {
          isResolved isOutdated path line originalLine
          comments(first: 1) {
            nodes { author { login } body url originalCommit { abbreviatedOid } }
          }
        }
      }
    }
  }
}
"""

    def check_runs(self, sha: str) -> list[Item]:
        """Return the check runs on commit ``sha``."""
        pages = self._list(f"commits/{sha}/check-runs")
        return [run for page in pages for run in page.get("check_runs") or []]

    def reviews(self) -> list[Item]:
        """Return the PR's reviews."""
        return self._list(f"pulls/{self._number}/reviews")

    def issue_comments(self) -> list[Item]:
        """Return the PR's conversation comments."""
        return self._list(f"issues/{self._number}/comments")

    def review_threads(self) -> list[Item]:
        """Return the PR's review threads (GraphQL nodes), every page."""
        owner, _, name = self._repo.partition("/")
        pages = self.flatten(
            self._gh(
                "graphql",
                "--paginate",
                "-f",
                f"query={self.THREADS}",
                "-f",
                f"owner={owner}",
                "-f",
                f"name={name}",
                "-F",
                f"number={self._number}",
            )
        )
        threads: list[Item] = []
        for page in pages:
            if page.get("errors"):
                raise ApiError(f"GraphQL: {page['errors']}"[:300])
            pull = ((page.get("data") or {}).get("repository") or {}).get("pullRequest")
            if not pull:
                raise ApiError("GraphQL: no pull request in the answer")
            threads += pull["reviewThreads"]["nodes"]
        return threads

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
            path = f"repos/{self._repo}/issues/{self._number}/comments"
            self._gh("-X", "POST", path, "-f", f"body={body}")

    def _list(self, path: str) -> list[Item]:
        return self.flatten(self._gh("--paginate", f"repos/{self._repo}/{path}"))

    @staticmethod
    def flatten(text: str) -> list[Item]:
        """Return the items of ``gh api --paginate`` output: one JSON value per page.

        A page that is an array contributes its items; one that is an object, itself.
        """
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

    @classmethod
    def gh(cls, *args: str) -> str:
        """Run ``gh api`` with ``args`` and return its output; raise :class:`ApiError`.

        The one ``gh`` runner the packages beside this one reuse (the tech-debt collector).
        """
        return cls._gh(*args)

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
