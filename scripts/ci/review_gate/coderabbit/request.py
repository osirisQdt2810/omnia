"""Asking CodeRabbit for a FULL review of one head, once (:class:`FullReviewRequest`).

CodeRabbit reviews a PR on its own when it is opened. A later push gets no automatic review
(``auto_incremental_review: false`` in ``.coderabbit.yaml``): an incremental review reads only
the new diff and never raises again a finding left unfixed. So the gate asks for
``@coderabbitai full review`` of every later head, once: the request carries the head in a
hidden marker, and a request already on the PR for this head is not repeated.

On the PR's first head CodeRabbit's own review is the full review: the gate asks only when
CodeRabbit has reviewed an older commit already, or when its own review has not started
within :attr:`FullReviewRequest.GRACE` seconds.

Pure: stdlib only, no I/O.
"""

from __future__ import annotations

from typing import Any

Item = dict[str, Any]


class FullReviewRequest:
    """The gate's ``@coderabbitai full review`` comment for one head commit."""

    AUTHOR = "github-actions[bot]"
    COMMAND = "@coderabbitai full review"
    #: Seconds to wait for CodeRabbit's own review of a PR's first head before asking.
    GRACE = 5 * 60

    def __init__(self, head: str) -> None:
        self._head = head

    @property
    def marker(self) -> str:
        """Return the hidden line naming the head this request is for."""
        return f"<!-- omnia-review-gate full-review sha={self._head} -->"

    def body(self) -> str:
        """Return the comment that asks for the review."""
        return f"{self.COMMAND}\n\n{self.marker}\n"

    def posted(self, issue_comments: list[Item]) -> bool:
        """Whether the gate already asked for a full review of this head."""
        return any(
            (c.get("user") or {}).get("login") == self.AUTHOR
            and self.marker in (c.get("body") or "")
            for c in issue_comments
        )
