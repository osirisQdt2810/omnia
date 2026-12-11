"""Which review shards Claude reviews again, and how much of each.

Every push used to re-review every shard from scratch, even one that had approved and whose
files had not changed since. Each shard's marker (:class:`ReviewMarker`, its line in the
PR's marker comment) now decides its mode:

- ``carried``: the marker approved and none of the shard's files changed since its commit.
  No Claude run; the verdict is APPROVE, carried from that commit.
- ``delta``: a marker exists and some shard files changed since — or it was BLOCKING, so a
  blocked shard always runs again. The reviewer reviews the changed files and re-checks the
  previous findings.
- ``full``: no marker, or its commit is no longer an ancestor of HEAD (a force-push or a
  rebase dropped it, so "changed since" means nothing). The whole shard is reviewed.

Stdlib only: CI runs it straight after checkout, before anything is installed.
"""

from __future__ import annotations

import re
import subprocess
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Protocol

from scripts.ci.review_marker import ReviewMarker


class History(Protocol):
    """What the plan asks of the repository's history (a fake in the tests)."""

    def is_ancestor(self, sha: str) -> bool:
        """Return whether ``sha`` is an ancestor of (or is) HEAD."""

    def changed_since(self, sha: str) -> set[str]:
        """Return the paths that differ between ``sha`` and HEAD."""


class GitHistory:
    """:class:`History` read from the git checkout at ``root`` (it needs the full history)."""

    def __init__(self, root: Path) -> None:
        """Read the repository checked out at ``root``."""
        self._root = root

    def _git(self, *args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            ["git", *args], cwd=self._root, capture_output=True, text=True, check=False
        )

    def is_ancestor(self, sha: str) -> bool:
        """Return whether ``sha`` is HEAD or behind it; False for a commit git does not know."""
        return self._git("merge-base", "--is-ancestor", sha, "HEAD").returncode == 0

    def changed_since(self, sha: str) -> set[str]:
        """Return the paths ``git diff --name-only -z <sha> HEAD`` lists.

        NUL-delimited and literal, the same format as the PR's file list, so a name git would
        quote (``café.txt``) still matches.

        Raises:
            RuntimeError: git failed, so what changed is unknown.
        """
        done = self._git("diff", "--name-only", "-z", sha, "HEAD")
        if done.returncode != 0:
            raise RuntimeError(f"git diff {sha} HEAD failed: {done.stderr.strip()}")
        return {path for path in done.stdout.split("\0") if path}


@dataclass(frozen=True)
class ShardReview:
    """One shard's mode, the files its reviewer must read, and the marker it builds on."""

    shard: str
    mode: str
    #: ``full``: every shard file; ``delta``: those changed since the marker; ``carried``: none.
    files: tuple[str, ...]
    marker: ReviewMarker | None = None

    def as_json(self) -> dict[str, Any]:
        """Return the mode as the workflow reads it from the scope job's outputs."""
        entry: dict[str, Any] = {"mode": self.mode, "files": len(self.files)}
        if self.marker is not None and self.mode != ReviewPlan.FULL:
            entry["sha"] = self.marker.sha
            entry["previous"] = self.marker.verdict
        if self.mode == ReviewPlan.CARRIED and self.marker is not None:
            entry["reason"] = f"carried from {self.marker.sha}"
        return entry

    def write(self, directory: Path) -> None:
        """Write a delta review's inputs beside the shard's file list.

        ``<shard>.delta.txt`` lists the files changed since the marker, ``<shard>.previous.md``
        holds the comment the marker ends: the findings the delta reviewer re-checks.
        """
        if self.mode != ReviewPlan.DELTA or self.marker is None:
            return
        directory.mkdir(parents=True, exist_ok=True)
        text = "".join(f"{path}\n" for path in self.files)
        (directory / f"{self.shard}.delta.txt").write_text(text, encoding="utf-8")
        previous = self.marker.body or "(The previous review comment was not found.)\n"
        (directory / f"{self.shard}.previous.md").write_text(previous, encoding="utf-8")


class ReviewPlan:
    """Decide each shard's mode from its newest marker and what changed since."""

    CARRIED = "carried"
    DELTA = "delta"
    FULL = "full"
    CHUNK_ID = re.compile(r"-\d+$")  # "<shard>-<n>": a generated chunk

    def __init__(self, history: History, config: str = "") -> None:
        """Read what changed from ``history``; ``config`` digests the current shard areas."""
        self._history = history
        self._config = config

    def review_of(
        self, shard: str, files: list[str], marker: ReviewMarker | None
    ) -> ShardReview:
        """Return the review ``shard`` (whose PR files are ``files``) needs after ``marker``."""
        if marker is None or not self._history.is_ancestor(marker.sha):
            return ShardReview(shard, self.FULL, tuple(files))
        if marker.config != self._config:
            # Reviewed under other areas: the shard may now hold files that review never read.
            return ShardReview(shard, self.FULL, tuple(files))
        try:
            changed = self._history.changed_since(marker.sha)
        except RuntimeError:
            return ShardReview(shard, self.FULL, tuple(files))
        delta = tuple(path for path in files if path in changed)
        if self.CHUNK_ID.search(shard):
            # A chunk's members shift when another file of its area changes, so an approval
            # may not cover a file it now holds: chunks are always reviewed in full.
            return ShardReview(shard, self.FULL, tuple(files))
        if marker.verdict == "APPROVE" and not delta:
            return ShardReview(shard, self.CARRIED, (), marker)
        return ShardReview(shard, self.DELTA, delta, marker)

    def plan(
        self, shards: Mapping[str, list[str]], markers: Mapping[str, ReviewMarker]
    ) -> dict[str, ShardReview]:
        """Return ``{shard: review}`` for every shard, in the shards' order."""
        return {
            name: self.review_of(name, files, markers.get(name))
            for name, files in shards.items()
        }
