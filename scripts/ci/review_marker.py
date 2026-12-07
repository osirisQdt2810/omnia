"""The hidden marker a review shard's comment ends with, and the newest one per shard.

The review-shard job appends, as the last line of the shard's comment::

    <!-- omnia-review shard=<shard> sha=<head sha reviewed> verdict=<APPROVE|BLOCKING> -->

The next run reads it back to review only what changed since (:mod:`scripts.ci.review_plan`).
A marker counts only when a bot wrote the comment (a person could type one into any comment),
the comment's first line is that shard's heading, and the marker is its last line: a marker the
reviewer quoted mid-comment is not one.

Stdlib only: CI runs it straight after checkout, before anything is installed.
"""

from __future__ import annotations

import json
import re
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class ReviewMarker:
    """One shard's review: which commit it reviewed, its verdict, and the comment it closes."""

    shard: str
    sha: str
    verdict: str
    #: The whole comment the marker ends: the previous findings a delta review re-checks.
    body: str = field(default="", compare=False, repr=False)

    #: The logins whose comments count. Both are GitHub Apps: the review action posts as
    #: ``claude[bot]``, ``gh`` with the workflow token as ``github-actions[bot]``. No person can
    #: hold a login with brackets in it.
    BOTS = frozenset({"claude[bot]", "github-actions[bot]"})

    #: The first line of a shard's comment, as the review prompt asks for it.
    HEADING = "## Claude review: {shard}"

    PATTERN = re.compile(
        r"<!-- omnia-review shard=(?P<shard>[\w.-]+) sha=(?P<sha>[0-9a-f]{7,40})"
        r" verdict=(?P<verdict>APPROVE|BLOCKING) -->"
    )

    def render(self) -> str:
        """Return the marker line, exactly as the workflow appends it."""
        return f"<!-- omnia-review shard={self.shard} sha={self.sha} verdict={self.verdict} -->"

    @classmethod
    def parse(cls, comment: Mapping[str, Any]) -> ReviewMarker | None:
        """Return the marker ``comment`` ends with, or None when it carries no valid one."""
        user = comment.get("user") or {}
        if user.get("login") not in cls.BOTS:
            return None
        body = str(comment.get("body") or "")
        lines = [line.strip() for line in body.splitlines() if line.strip()]
        if not lines:
            return None
        found = cls.PATTERN.fullmatch(lines[-1])
        if found is None or lines[0] != cls.HEADING.format(shard=found["shard"]):
            return None
        return cls(found["shard"], found["sha"], found["verdict"], body)

    @classmethod
    def newest(cls, comments: Iterable[Mapping[str, Any]]) -> dict[str, ReviewMarker]:
        """Return ``{shard: marker}`` from the most recently created marked comment per shard."""
        ordered = sorted(
            comments, key=lambda comment: str(comment.get("created_at") or "")
        )
        markers: dict[str, ReviewMarker] = {}
        for comment in ordered:
            marker = cls.parse(comment)
            if marker is not None:
                markers[marker.shard] = marker
        return markers

    @staticmethod
    def load_comments(text: str) -> list[dict[str, Any]]:
        """Return the comment objects in ``text``: what ``gh api --paginate`` printed.

        Paginated output is one JSON array per page, printed back to back (``[...][...]``),
        which no single ``json.loads`` accepts; this reads every value in turn and flattens
        the arrays.
        """
        decoder = json.JSONDecoder()
        comments: list[dict[str, Any]] = []
        index = 0
        while True:
            while index < len(text) and text[index].isspace():
                index += 1
            if index >= len(text):
                return comments
            value, index = decoder.raw_decode(text, index)
            items = value if isinstance(value, list) else [value]
            comments.extend(item for item in items if isinstance(item, dict))
