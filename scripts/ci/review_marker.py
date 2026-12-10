"""One shard's review marker: the commit its last review read and the verdict.

A marker is one line of the PR's marker comment (:class:`MarkerBoard`): a visible note and,
hidden in an HTML comment, what the next run machine-reads::

    - Review marker: `gui` reviewed at `8e02f5d` → APPROVE <!-- omnia-review shard=gui
      sha=<full head sha> verdict=APPROVE comment=<id of the shard's review comment> -->

(one line in the comment; wrapped here). The next run reads it back to review only what
changed since (:mod:`scripts.ci.review_plan`).

Stdlib only: CI runs it straight after checkout, before anything is installed.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field


@dataclass(frozen=True)
class ReviewMarker:
    """One shard's review: which commit it read, its verdict, and its review comment."""

    shard: str
    sha: str
    verdict: str
    #: The id of the shard's review comment (posted by the review action), when it was found.
    comment: int | None = None
    #: That comment's text: the previous findings a delta review re-checks.
    body: str = field(default="", compare=False, repr=False)
    #: The digest of the shard areas the review ran under (:meth:`ReviewShards.config_digest`):
    #: a review under other areas may not have covered every file the shard holds now.
    config: str = ""

    PATTERN = re.compile(
        r"<!-- omnia-review shard=(?P<shard>[\w.-]+) sha=(?P<sha>[0-9a-f]{40})"
        r" verdict=(?P<verdict>APPROVE|BLOCKING)(?: config=(?P<config>[0-9a-f]+))?"
        r"(?: comment=(?P<comment>\d+))? -->"
    )

    def render(self) -> str:
        """Return the marker's line in the marker comment."""
        hidden = f"shard={self.shard} sha={self.sha} verdict={self.verdict}"
        if self.config:
            hidden += f" config={self.config}"
        if self.comment is not None:
            hidden += f" comment={self.comment}"
        return (
            f"- Review marker: `{self.shard}` reviewed at `{self.sha[:7]}` → {self.verdict}"
            f" <!-- omnia-review {hidden} -->"
        )

    @classmethod
    def parse(cls, line: str) -> ReviewMarker | None:
        """Return the marker hidden in ``line``, or None when it holds none."""
        found = cls.PATTERN.search(line)
        if found is None:
            return None
        comment = int(found["comment"]) if found["comment"] else None
        return cls(
            found["shard"],
            found["sha"],
            found["verdict"],
            comment,
            config=found["config"] or "",
        )
