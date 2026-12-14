"""A PR with Cubic's real review of omnia-infer #74 (the action's ``fixtures/cubic/``), and a
Cubic that may or may not answer a review request (:class:`CubicPullRequest`)."""

from __future__ import annotations

import copy
import json
from typing import Any

from tests.scripts.ci.review_gate.recorded import FIXTURES

RECORDED = json.loads((FIXTURES / "cubic" / "omnia_infer_74.json").read_text("utf-8"))
#: The head Cubic reviewed in the recording.
HEAD = RECORDED["review"]["commit_id"]


def recorded_threads() -> list[dict[str, Any]]:
    """Cubic's four recorded threads (a fresh copy)."""
    return copy.deepcopy(RECORDED["threads"])


def cubic_comment(text: str, confidence: int = 9) -> str:
    """The body of an inline Cubic comment, as Cubic writes it."""
    return (
        "<!-- cubic:v=00000000-0000-0000-0000-000000000000 -->\n"
        "<!-- cubic:review-run=11111111-1111-1111-1111-111111111111 -->\n"
        f'<!-- metadata:{{"confidence":{confidence}}} -->\n{text}'
    )


def cubic_thread(
    text: str,
    path: str = "app/users.py",
    line: int = 5,
    resolved: bool = False,
    confidence: int = 9,
) -> dict[str, Any]:
    """One GraphQL thread whose first comment is Cubic's ``text`` (``P1: …``)."""
    return {
        "id": f"PRRT_cubic_{line}",
        "isResolved": resolved,
        "isOutdated": False,
        "path": path,
        "line": line,
        "originalLine": line,
        "comments": {
            "nodes": [
                {
                    "author": {"login": "cubic-dev-ai"},
                    "body": cubic_comment(text, confidence),
                    "url": f"https://github.com/example/repo/pull/7#discussion_r{line}",
                    "originalCommit": {"oid": HEAD, "abbreviatedOid": HEAD[:7]},
                }
            ]
        },
    }


class CubicPullRequest:
    """A PR in memory; ``answers`` says whether Cubic reviews when asked."""

    def __init__(
        self,
        reviews: list[dict[str, Any]] | None = None,
        threads: list[dict[str, Any]] | None = None,
        answers: bool = False,
        texts: dict[str, str] | None = None,
    ) -> None:
        self._reviews = list(reviews if reviews is not None else [])
        self.threads = list(threads if threads is not None else [])
        self.answers = answers
        self.texts = dict(texts or {})
        self.comments: list[dict[str, Any]] = []
        #: ``base commit -> the compare's files`` (missing: not comparable).
        self.compares: dict[str, list[dict[str, Any]] | None] = {}
        self.replies: list[tuple[str, str]] = []
        self.edits: list[tuple[int, str]] = []

    def reviews(self):
        return self._reviews

    def review_threads(self):
        return self.threads

    def issue_comments(self):
        return self.comments

    def files(self):
        return [{"filename": path} for path in self.texts]

    def file_text(self, path, ref):
        return self.texts.get(path)

    def compare_files(self, base, head):
        return self.compares.get(base)

    def comment(self, body):
        self.comments.append(
            {
                "user": {"login": "github-actions[bot]"},
                "body": body,
                "created_at": "now",
            }
        )
        if self.answers:
            self._reviews.append(copy.deepcopy(RECORDED["review"]))

    def reply_to_thread(self, thread_id, body):
        self.replies.append((thread_id, body))

    def edit_review_comment(self, comment_id, body):
        self.edits.append((comment_id, body))
