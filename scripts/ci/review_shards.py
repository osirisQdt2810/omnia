"""Split a PR's changed files into the shards the Claude review reviews in parallel.

One reviewer over a very large diff finds a few blockers and stops: a 297-file PR took seven
review rounds, each surfacing 1-3 different blockers. A small PR stays ONE shard ("all"); a large
one is split by area so each reviewer has a slice it can read file by file.

Usage::

    python -m scripts.ci.review_shards changed-files.txt shard-dir/ [comments.json]

Reads one path per line, writes ``shard-dir/<shard>.txt`` (one path per line) for every
non-empty shard, and prints on stdout the JSON the workflow reads::

    {"shards": [every shard], "review": [the shards Claude reviews], "modes": {shard: mode}}

Given the PR's comments (``gh api --paginate`` output), each shard's line in the PR's marker
comment (:class:`MarkerBoard`) decides whether it is ``carried``, ``delta`` or ``full``
(:class:`ReviewPlan`, which reads the git history of the current directory); a delta shard
also gets ``<shard>.delta.txt`` and ``<shard>.previous.md``. Without comments every shard is ``full``. The shards are always
computed from the WHOLE PR file list, so the set stays stable from push to push. Shard sizes
and modes go to stderr.

Stdlib only: CI runs it straight after checkout, before anything is installed.
"""

from __future__ import annotations

import json
import sys
from collections.abc import Iterable
from pathlib import Path

from scripts.ci.marker_board import MarkerBoard
from scripts.ci.review_marker import ReviewMarker
from scripts.ci.review_plan import GitHistory, ReviewPlan
from scripts.console import Utf8Console


class ReviewShards:
    """The area table, and a changed-file list partitioned by it."""

    #: More changed files than this and the review is sharded by area.
    THRESHOLD = 60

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

        Blank lines and duplicates are ignored. Up to :attr:`THRESHOLD` files stay one
        :attr:`SINGLE` shard — always present, even for an empty diff, so the matrix is never
        empty. Above it, each file goes to exactly one area shard, in table order.
        """
        files = list(dict.fromkeys(p.strip() for p in paths if p.strip()))
        if len(files) <= cls.THRESHOLD:
            return {cls.SINGLE: files}
        shards: dict[str, list[str]] = {name: [] for name in cls.names()}
        for path in files:
            shards[cls.area_of(path)].append(path)
        return {name: members for name, members in shards.items() if members}

    @staticmethod
    def write(shards: dict[str, list[str]], directory: Path) -> None:
        """Write each shard's files to ``directory/<shard>.txt``, one path per line."""
        directory.mkdir(parents=True, exist_ok=True)
        for name, members in shards.items():
            text = "".join(f"{path}\n" for path in members)
            (directory / f"{name}.txt").write_text(text, encoding="utf-8")


def main(argv: list[str]) -> int:
    """Split the file list in ``argv[1]`` into ``argv[2]``; print the shards and their modes."""
    Utf8Console.enable()
    if len(argv) not in (3, 4):
        print(__doc__, file=sys.stderr)
        return 2
    paths = Path(argv[1]).read_text(encoding="utf-8").splitlines()
    shards = ReviewShards.partition(paths)
    directory = Path(argv[2])
    ReviewShards.write(shards, directory)
    markers: dict[str, ReviewMarker] = {}
    if len(argv) == 4:
        markers = MarkerBoard.from_text(
            Path(argv[3]).read_text(encoding="utf-8")
        ).markers()
    reviews = ReviewPlan(GitHistory(Path.cwd())).plan(shards, markers)
    for name, review in reviews.items():
        review.write(directory)
        print(
            f"{name}: {len(shards[name])} files, {review.mode} ({len(review.files)} to review)",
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
