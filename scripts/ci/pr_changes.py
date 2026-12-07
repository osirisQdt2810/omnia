"""The PR's diff read from git, classified into mechanical and review files.

The workflow hands :mod:`scripts.ci.review_shards` only the PR's file names (the files API);
the classification (:class:`~scripts.ci.mechanical_diff.MechanicalDiff`) needs the diff, so this
reads it from the checkout: ``git diff -M -U0 <merge base> HEAD``. The base is the first of
these git knows, merged with HEAD:

1. the PR's base commit, from the event payload (``GITHUB_EVENT_PATH``, set by every Actions
   step);
2. ``origin/<GITHUB_BASE_REF>``;
3. ``origin/main`` (a local dry run).

No base, or a failed diff, means no mechanical file: every file is reviewed, as before.

Stdlib only: CI runs it straight after checkout, before anything is installed.
"""

from __future__ import annotations

import json
import os
import subprocess
from collections.abc import Iterable
from pathlib import Path

from scripts.ci.mechanical_diff import MechanicalDiff


class PullRequestChanges:
    """The checkout at ``root``: its PR base, its diff, and the mechanical files in it."""

    #: The base used when nothing in the environment names one.
    DEFAULT_BASE = "origin/main"

    def __init__(self, root: Path) -> None:
        """Read the repository checked out at ``root`` (it needs the base in its history)."""
        self._root = root

    def _git(
        self, *args: str, stdin: bytes | None = None
    ) -> subprocess.CompletedProcess[bytes]:
        return subprocess.run(
            ["git", "-c", "core.quotePath=false", *args],
            cwd=self._root,
            input=stdin,
            capture_output=True,
            check=False,
        )

    @classmethod
    def candidates(cls) -> list[str]:
        """Return the revisions that may be the PR's base, most precise first."""
        found: list[str] = []
        event = os.environ.get("GITHUB_EVENT_PATH")
        if event:
            try:
                payload = json.loads(Path(event).read_text(encoding="utf-8"))
                sha = payload["pull_request"]["base"]["sha"]
            except (OSError, ValueError, KeyError, TypeError):
                sha = None
            if isinstance(sha, str) and sha:
                found.append(sha)
        ref = os.environ.get("GITHUB_BASE_REF")
        if ref:
            found.append(f"origin/{ref}")
        found.append(cls.DEFAULT_BASE)
        return found

    def base(self) -> str | None:
        """Return the merge base of HEAD with the first base candidate git knows, or None."""
        for candidate in self.candidates():
            done = self._git("merge-base", candidate, "HEAD")
            if done.returncode == 0 and done.stdout.strip():
                return done.stdout.decode().strip()
        return None

    def patch(self, base: str) -> str | None:
        """Return ``git diff -M -U0 <base> HEAD`` (renames found exhaustively), or None."""
        done = self._git(
            "diff",
            "-M",
            "-l0",
            "-U0",
            "--no-color",
            "--no-ext-diff",
            "--no-textconv",
            "--src-prefix=a/",
            "--dst-prefix=b/",
            base,
            "HEAD",
        )
        if done.returncode != 0:
            return None
        return done.stdout.decode("utf-8", errors="replace")

    def sources(self, specs: Iterable[str]) -> dict[str, str]:
        """Return ``{"<rev>:<path>": text}`` for every spec git has a blob for."""
        wanted = list(dict.fromkeys(specs))
        if not wanted:
            return {}
        done = self._git(
            "cat-file", "--batch", stdin="".join(f"{s}\n" for s in wanted).encode()
        )
        if done.returncode != 0:
            return {}
        out, index, found = done.stdout, 0, {}
        for spec in wanted:
            end = out.index(b"\n", index)
            header = out[index:end].split()
            index = end + 1
            if len(header) != 3 or header[1] != b"blob":
                continue  # "<spec> missing", or not a file
            size = int(header[2])
            found[spec] = out[index : index + size].decode("utf-8", errors="replace")
            index += size + 1
        return found

    def mechanical(self) -> set[str]:
        """Return the PR's mechanical paths; none when the base or the diff is unknown."""
        base = self.base()
        if base is None:
            return set()
        patch = self.patch(base)
        if patch is None:
            return set()
        diff = MechanicalDiff(patch)
        revision = {MechanicalDiff.OLD: base, MechanicalDiff.NEW: "HEAD"}
        # Every source a hunk may need, read in ONE git call.
        texts = self.sources(f"{revision[side]}:{path}" for side, path in diff.needs())
        return diff.mechanical(lambda side, path: texts.get(f"{revision[side]}:{path}"))
