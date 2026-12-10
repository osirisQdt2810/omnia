"""The PR's ONE marker comment: each shard's last review, kept up to date by the workflow.

The "Claude review" job posts it once as ``github-actions[bot]`` and edits it in place after
every run, one :class:`ReviewMarker` line per shard. A single writer (the aggregate job, after
every shard finished) means the parallel shard jobs never race to edit it. Only that author's
comment counts: a person, or the review action posting as ``claude[bot]``, could type a marker
into any other comment.

Usage (the "Claude review" job)::

    python -m scripts.ci.marker_board comments.json <head sha> verdicts/

``comments.json`` is ``gh api --paginate`` output; ``verdicts/<shard>`` holds a shard's verdict
and ``verdicts/<shard>.comment`` the id of its review comment. Prints
``{"id": <marker comment id or null>, "body": <new body>}``, or nothing when no shard was
reviewed in this run.

Stdlib only: CI runs it straight after checkout, before anything is installed.
"""

from __future__ import annotations

import json
import os
import sys
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from scripts.ci.review_marker import ReviewMarker
from scripts.console import Utf8Console


class MarkerBoard:
    """The PR's comments, and the marker comment among them."""

    #: The only author whose marker comment counts: the workflow's own token.
    AUTHOR = "github-actions[bot]"

    #: The marker comment's first line.
    HEADING = "## Claude review markers"

    INTRO = (
        "Each shard's last Claude review: the head commit it read and its verdict. The next"
        " push reviews only what changed since. Kept by CI; do not edit."
    )

    def __init__(self, comments: list[dict[str, Any]]) -> None:
        """Hold the PR's ``comments``, as the issues API lists them."""
        self._comments = comments

    @classmethod
    def from_text(cls, text: str) -> MarkerBoard:
        """Return the board for what ``gh api --paginate`` printed.

        Paginated output may be one JSON array per page, printed back to back (``[...][...]``),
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
                return cls(comments)
            value, index = decoder.raw_decode(text, index)
            items = value if isinstance(value, list) else [value]
            comments.extend(item for item in items if isinstance(item, dict))

    def comment(self) -> dict[str, Any] | None:
        """Return the marker comment: the newest by :attr:`AUTHOR` under :attr:`HEADING`."""
        found = None
        for comment in sorted(
            self._comments, key=lambda c: str(c.get("created_at") or "")
        ):
            user = comment.get("user") or {}
            lines = str(comment.get("body") or "").strip().splitlines()
            if (
                user.get("login") == self.AUTHOR
                and lines
                and lines[0].strip() == self.HEADING
            ):
                found = comment
        return found

    def markers(self) -> dict[str, ReviewMarker]:
        """Return ``{shard: marker}``, each with the text of the review comment it names."""
        board = self.comment()
        if board is None:
            return {}
        bodies = {c.get("id"): str(c.get("body") or "") for c in self._comments}
        markers: dict[str, ReviewMarker] = {}
        for line in str(board.get("body") or "").splitlines():
            marker = ReviewMarker.parse(line)
            if marker is not None:
                body = bodies.get(marker.comment, "")
                markers[marker.shard] = ReviewMarker(
                    marker.shard,
                    marker.sha,
                    marker.verdict,
                    marker.comment,
                    body,
                    marker.config,
                )
        return markers

    def updated(self, reviewed: Mapping[str, ReviewMarker]) -> str:
        """Return the marker comment's body with the ``reviewed`` shards' lines replaced."""
        markers = {**self.markers(), **reviewed}
        lines = [markers[shard].render() for shard in sorted(markers)]
        return "\n".join([self.HEADING, "", self.INTRO, "", *lines]) + "\n"

    #: The artifact folder each shard's files are downloaded to: ``<PREFIX><shard>/``.
    PREFIX = "review-verdict-"

    @classmethod
    def read_verdicts(
        cls, directory: Path, sha: str, config: str = ""
    ) -> dict[str, ReviewMarker]:
        """Return a marker for every shard verdict in ``directory``, all reviewed at ``sha``.

        Each shard has its own folder, ``<PREFIX><shard>/`` holding ``verdict`` and, when its
        review comment was found, ``comment`` (its id), so no shard's file can be mistaken for
        another's. A shard without a ``verdict`` file did not complete a review: it gets no
        marker, so the next run builds on the last usable one. A verdict other than APPROVE is
        recorded as BLOCKING, as the gate reads it.
        """
        reviewed: dict[str, ReviewMarker] = {}
        if not directory.is_dir():
            return reviewed
        for folder in sorted(directory.iterdir()):
            verdict_file = folder / "verdict"
            if not folder.name.startswith(cls.PREFIX) or not verdict_file.is_file():
                continue
            shard = folder.name[len(cls.PREFIX) :]
            verdict = verdict_file.read_text(encoding="utf-8").strip()
            verdict = verdict if verdict == "APPROVE" else "BLOCKING"
            id_file = folder / "comment"
            raw = (
                id_file.read_text(encoding="utf-8").strip() if id_file.is_file() else ""
            )
            comment = int(raw) if raw.isdigit() else None
            if verdict == "BLOCKING" and comment is None:
                # A block whose findings cannot be read back is no baseline: the next run
                # builds on the last usable marker instead of an empty delta.
                continue
            reviewed[shard] = ReviewMarker(shard, sha, verdict, comment, config=config)
        return reviewed


def main(argv: list[str]) -> int:
    """Print the marker comment's new body for the verdicts in ``argv[3]``."""
    Utf8Console.enable()
    if len(argv) != 4:
        print(__doc__, file=sys.stderr)
        return 2
    from scripts.ci.review_shards import ReviewShards  # the areas the review ran under

    ReviewShards.configure_from(os.environ)
    board = MarkerBoard.from_text(Path(argv[1]).read_text(encoding="utf-8"))
    reviewed = MarkerBoard.read_verdicts(
        Path(argv[3]),
        argv[2],
        ReviewShards.config_digest(
            ReviewShards.skips_mechanical(os.environ),
            os.environ.get("REVIEW_SCOPE", ""),
        ),
    )
    if not reviewed:
        return 0
    existing = board.comment()
    print(
        json.dumps(
            {"id": existing and existing.get("id"), "body": board.updated(reviewed)}
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
