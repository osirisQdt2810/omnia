"""Split a PR's changed files into the shards the Claude review reviews in parallel.

One reviewer over a very large diff finds a few blockers and stops: a 297-file PR took seven
review rounds, each surfacing 1-3 different blockers. A small PR stays ONE shard ("all"); a large
one is split by area so each reviewer has a slice it can read file by file.

Usage::

    python -m scripts.ci.review_shards changed-files.txt shard-dir/ [comments.json]

``REVIEW_SHARD_AREAS`` (a JSON map ``{shard: [path prefixes]}``) replaces Omnia's areas with
another repo's (:meth:`ReviewShards.configure`). Reads one path per line, writes ``shard-dir/<shard>.txt`` for every non-empty shard, and prints
on stdout the JSON the workflow reads::

    {"shards": [every shard], "review": [the shards Claude reviews], "modes": {shard: mode}}

Given the PR's comments (``gh api --paginate`` output), each shard's line in the PR's marker
comment (:class:`MarkerBoard`) decides whether it is ``carried``, ``delta`` or ``full``
(:class:`ReviewPlan`, which reads the git history of the current directory); a delta shard
also gets ``<shard>.delta.txt`` and ``<shard>.previous.md``. Without comments every shard is
``full``. The shards are always computed from the WHOLE PR file list, so the set stays stable
from push to push. Shard sizes and modes go to stderr.

Mechanical files (:class:`~scripts.ci.pr_changes.PullRequestChanges`: pure renames, import and
module-path-only edits, verified by tests) stay in their shard's file but under a separate
section the reviewer does not read; only the REVIEW files count towards a shard's mode, its
delta and its size. A shard file with no mechanical file is the plain list it always was.

A shard with more than :attr:`ReviewShards.CHUNK` review files is split into ``<shard>-1``,
``<shard>-2``, ... of at most that many each, so one 75-minute Claude job can read every one.
Chunks are cut from the review files in sorted path order (directory locality), and each
chunk's marker is its own. Trade-off: the cut is positional, so a review file added to or
dropped from the PR shifts the boundaries of the chunks AFTER it: an unchanged file can move
into the next chunk, which treats it as already reviewed (it was, by the chunk it came from).
The chunks before it keep their names and files. Cutting by a hash would keep files put but
lose the locality a reviewer needs.

Stdlib only: CI runs it straight after checkout, before anything is installed.
"""

from __future__ import annotations

import bisect
import hashlib
import json
import os
import re
import sys
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from pathlib import Path

from scripts.ci.marker_board import MarkerBoard
from scripts.ci.pr_changes import PullRequestChanges
from scripts.ci.review_marker import ReviewMarker
from scripts.ci.review_plan import GitHistory, ReviewPlan
from scripts.console import Utf8Console


@dataclass(frozen=True)
class ShardFiles:
    """One shard's files: those its reviewer reads, and the mechanical ones it only lists."""

    review: tuple[str, ...]
    mechanical: tuple[str, ...] = ()

    REVIEW_HEADING = "# REVIEW: review every file listed below, one by one."
    MECHANICAL_HEADING = (
        "# MECHANICAL (verified by tests): pure renames, or changes only to imports and to module"
        " paths in comments and docstrings. test_import_paths, test_docstring_refs,"
        " test_path_references and the full suite check them. Listed for completeness; do NOT"
        " review them."
    )

    def render(self) -> str:
        """Return the shard file: the plain review list, or both sections when any is mechanical."""
        review = "".join(f"{path}\n" for path in self.review)
        if not self.mechanical:
            return review
        mechanical = "".join(f"{path}\n" for path in self.mechanical)
        review = review or "# (none: every file of this shard is mechanical)\n"
        return (
            f"{self.REVIEW_HEADING}\n{review}\n{self.MECHANICAL_HEADING}\n{mechanical}"
        )


class ReviewShards:
    """The area table, and a changed-file list partitioned by it."""

    #: More changed files than this and the review is sharded by area.
    THRESHOLD = 60

    #: More review files than this and a shard is split into chunks of at most this many.
    CHUNK = 60

    #: The one shard a small PR gets.
    SINGLE = "all"

    #: (shard, path prefixes). FIRST match wins, so the order matters. A source area takes its
    #: mirrored tests too (tests/ mirrors src/omnia/): code and its tests are reviewed together.
    #: The specific core areas come before the ``core/`` catch-alls, so every ``src/omnia`` path
    #: not claimed earlier (the rest of core, the package root) lands in ``core-runtime``, and
    #: so does every ``tests/core`` path not claimed earlier.
    AREAS: tuple[tuple[str, tuple[str, ...]], ...] = (
        # The speech providers get their own shard so core-providers stays under ~80 files on a
        # PR as large as #272 (302 files).
        (
            "core-speech-providers",
            (
                "src/omnia/core/intelligence/providers/tts/",
                "src/omnia/core/intelligence/providers/stt/",
                "tests/core/intelligence/providers/tts/",
                "tests/core/intelligence/providers/stt/",
            ),
        ),
        (
            "core-providers",
            (
                "src/omnia/core/intelligence/providers/",
                "tests/core/intelligence/providers/",
            ),
        ),
        (
            "core-assistant",
            (
                "src/omnia/core/intelligence/assistant/",
                "src/omnia/core/intelligence/assistant/agent/",
                "tests/core/intelligence/assistant/",
                "tests/core/intelligence/assistant/agent/",
            ),
        ),
        ("plugins", ("src/omnia/plugins/", "tests/plugins/")),
        ("gui", ("src/omnia/gui/", "tests/gui/")),
        (
            "core-runtime",
            (
                "src/omnia/core/system/native_runtimes/",
                "src/omnia/core/intelligence/speech/audio/",
                "src/omnia/core/system/network/",
                "src/omnia/core/components/config/",
                "src/omnia/core/",
                "src/omnia/",
                "tests/core/",
            ),
        ),
        # Bulky and rarely subtle: kept apart so they do not crowd the scripts and tests below.
        ("vendor-docs", ("vendor/", "docs/")),
    )

    #: Everything no area claims: scripts/, the repo-level tests (architecture, scripts, smoke,
    #: ...), .claude/, .github/, config/, models/, ...
    REST = "scripts-tests-rest"

    @classmethod
    def names(cls) -> tuple[str, ...]:
        """Return every area's shard name in table order, the catch-all last."""
        return (*(name for name, _ in cls.AREAS), cls.REST)

    #: A shard id the planner, the artifacts and the marker all accept: no dots (``api.delta``
    #: would collide with ``api``'s delta list), no spaces (the marker cannot read them back).
    SHARD_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]*")

    @classmethod
    def configure(cls, areas: str) -> None:
        """Use another repo's areas: ``areas`` is a JSON map, ``{shard: [path prefixes]}``.

        The shared PR review (``.github/workflows/reusable-pr-review.yml``) passes a repo's map in
        ``REVIEW_SHARD_AREAS``; ``{}`` leaves every file of a large PR in the rest shard.
        Without it, these areas are Omnia's own. A shard id must match :attr:`SHARD_ID`.
        """
        parsed = json.loads(areas)
        # "<shard>-<n>" names belong to generated chunks: a configured one could replace a chunk.
        bad = [
            name
            for name in parsed
            if not cls.SHARD_ID.fullmatch(name) or re.search(r"-\d+$", name)
        ]
        if bad or cls.REST in parsed or cls.SINGLE in parsed:
            raise ValueError(f"invalid shard ids: {bad or [cls.REST, cls.SINGLE]}")
        cls.AREAS = tuple((name, tuple(prefixes)) for name, prefixes in parsed.items())

    @classmethod
    def configure_from(cls, environ: Mapping[str, str]) -> None:
        """Configure from ``REVIEW_SHARD_AREAS`` when it is set."""
        areas = environ.get("REVIEW_SHARD_AREAS", "").strip()
        if areas:
            cls.configure(areas)

    @staticmethod
    def skips_mechanical(environ: Mapping[str, str]) -> bool:
        """Whether ``REVIEW_SKIP_MECHANICAL`` (default true) leaves mechanical files unreviewed."""
        return environ.get("REVIEW_SKIP_MECHANICAL", "true").strip().lower() != "false"

    @classmethod
    def config_digest(cls, skip_mechanical: bool = True, scope: str = "") -> str:
        """Return a short digest of the coverage settings (the areas, whether mechanical
        files are skipped, and ``scope``: the house rules and the reviewed base, from
        ``REVIEW_SCOPE``): a marker records the settings it was reviewed under, so new
        rules or another base never carry an earlier approval."""
        areas = [list(a) for a in cls.AREAS]
        text = json.dumps([cls.THRESHOLD, cls.CHUNK, areas, skip_mechanical, scope])
        return hashlib.sha256(text.encode("utf-8")).hexdigest()[:12]

    @classmethod
    def area_of(cls, path: str) -> str:
        """Return the shard that owns ``path``: the first area with a matching prefix."""
        for name, prefixes in cls.AREAS:
            if path.startswith(prefixes):
                return name
        return cls.REST

    @classmethod
    def partition(cls, paths: Iterable[str]) -> dict[str, list[str]]:
        """Return ``{shard: files}`` for the changed ``paths``, empty shards dropped.

        Blank lines and duplicates are ignored; a path is kept literally (a leading space is
        part of a file's name, and the history it is compared with keeps it). Up to :attr:`THRESHOLD` files stay one
        :attr:`SINGLE` shard — always present, even for an empty diff, so the matrix is never
        empty. Above it, each file goes to exactly one area shard, in table order.
        """
        files = list(dict.fromkeys(p for p in paths if p.strip()))
        if len(files) <= cls.THRESHOLD:
            return {cls.SINGLE: files}
        shards: dict[str, list[str]] = {name: [] for name in cls.names()}
        for path in files:
            shards[cls.area_of(path)].append(path)
        return {name: members for name, members in shards.items() if members}

    @classmethod
    def chunked(
        cls, shards: Mapping[str, list[str]], mechanical: set[str]
    ) -> dict[str, ShardFiles]:
        """Return ``{shard or chunk: files}``: each shard's files split by kind, big ones chunked.

        A shard with at most :attr:`CHUNK` review files keeps its name. A bigger one becomes
        ``<shard>-1``, ``<shard>-2``, ...: its review files in sorted path order, :attr:`CHUNK`
        per chunk, and each mechanical file in the chunk whose path range holds it.
        """
        result: dict[str, ShardFiles] = {}
        for name, members in shards.items():
            review = sorted(path for path in members if path not in mechanical)
            listed = sorted(path for path in members if path in mechanical)
            if len(review) <= cls.CHUNK:
                result[name] = ShardFiles(tuple(review), tuple(listed))
                continue
            cuts = review[:: cls.CHUNK]
            buckets: list[list[str]] = [[] for _ in cuts]
            for path in listed:
                buckets[max(bisect.bisect_right(cuts, path) - 1, 0)].append(path)
            for index, start in enumerate(range(0, len(review), cls.CHUNK)):
                result[f"{name}-{index + 1}"] = ShardFiles(
                    tuple(review[start : start + cls.CHUNK]), tuple(buckets[index])
                )
        return result

    @staticmethod
    def write(shards: Mapping[str, ShardFiles], directory: Path) -> None:
        """Write each shard's file to ``directory/<shard>.txt`` (:meth:`ShardFiles.render`)."""
        directory.mkdir(parents=True, exist_ok=True)
        for name, files in shards.items():
            (directory / f"{name}.txt").write_text(files.render(), encoding="utf-8")


def main(argv: list[str]) -> int:
    """Split the file list in ``argv[1]`` into ``argv[2]``; print the shards and their modes."""
    Utf8Console.enable()
    if len(argv) not in (3, 4):
        print(__doc__, file=sys.stderr)
        return 2
    ReviewShards.configure_from(os.environ)
    text = Path(argv[1]).read_text(encoding="utf-8")
    # `git diff --name-only -z` separates paths with NUL; a plain list, with newlines.
    # Only a plain list is trimmed: a NUL-separated name is literal.
    paths = (
        text.split("\0")
        if "\0" in text
        else [line.strip() for line in text.splitlines()]
    )
    # Mechanical files are listed but not reviewed only where tests verify them (Omnia's
    # import-path checks); the shared review turns it off for other repos.
    skip = ReviewShards.skips_mechanical(os.environ)
    mechanical = PullRequestChanges(Path.cwd()).mechanical() if skip else set()
    shards = ReviewShards.chunked(ReviewShards.partition(paths), mechanical)
    directory = Path(argv[2])
    ReviewShards.write(shards, directory)
    markers: dict[str, ReviewMarker] = {}
    if len(argv) == 4:
        markers = MarkerBoard.from_text(
            Path(argv[3]).read_text(encoding="utf-8")
        ).markers()
    reviews = ReviewPlan(
        GitHistory(Path.cwd()),
        ReviewShards.config_digest(skip, os.environ.get("REVIEW_SCOPE", "")),
    ).plan({name: list(files.review) for name, files in shards.items()}, markers)
    for name, review in reviews.items():
        review.write(directory)
        files = shards[name]
        print(
            f"{name}: {len(files.review)} review + {len(files.mechanical)} mechanical files,"
            f" {review.mode} ({len(review.files)} to review)",
            file=sys.stderr,
        )
    plan = {
        "shards": list(reviews),
        "review": [
            name
            for name, review in reviews.items()
            if review.mode != ReviewPlan.CARRIED
        ],
        "modes": {name: review.as_json() for name, review in reviews.items()},
    }
    print(json.dumps(plan))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
