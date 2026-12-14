"""One file of a PR's diff (:class:`FilePatch`), parsed into hunks a model can read (:class:`Hunk`).

The PR files API gives each changed file its unified-diff ``patch`` (none for a binary file or
one too large to show). A hunk is rendered with the NEW file's line number before every line
that exists there (an added or a context line), so the model can name a line GitHub accepts an
inline comment on: only those lines are :attr:`Hunk.commentable` (a removed line has no new
number). Files no review should spend a request on are skipped with a reason
(:meth:`FilePatch.skip_reason`): removed files, binary or oversized ones, lock files, vendored
or generated code, and golden/recorded test data.

Pure: stdlib only, no I/O.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import PurePosixPath
from typing import Any

#: ``(new line number or None, sign, text)``: sign is ``+``, ``-`` or a space.
Line = tuple[int | None, str, str]


@dataclass(frozen=True)
class Hunk:
    """One hunk of one file (or a window of a hunk too big for one request)."""

    path: str
    header: str
    lines: tuple[Line, ...]

    @property
    def commentable(self) -> frozenset[int]:
        """The new-file lines of this hunk an inline comment may sit on."""
        return frozenset(number for number, _, _ in self.lines if number is not None)

    def render(self) -> str:
        """The hunk as text: its header, then ``  NNN + text`` lines (no number when removed)."""
        rows = [self.header]
        for number, sign, text in self.lines:
            label = f"{number:>5}" if number is not None else "     "
            rows.append(f"{label} {sign} {text}")
        return "\n".join(rows)

    def windows(self, budget: int) -> list[Hunk]:
        """Split the hunk into pieces whose rendering fits ``budget`` characters."""
        pieces: list[list[Line]] = [[]]
        size = len(self.header) + 16
        for line in self.lines:
            cost = len(line[2]) + 9
            if pieces[-1] and size + cost > budget:
                pieces.append([])
                size = len(self.header) + 16
            pieces[-1].append(line)
            size += cost
        if len(pieces) == 1:
            return [self]
        total = len(pieces)
        return [
            Hunk(self.path, f"{self.header} (part {index}/{total})", tuple(piece))
            for index, piece in enumerate(pieces, 1)
        ]


class FilePatch:
    """One changed file of the PR, from the files API."""

    HEADER = re.compile(r"^@@ -\d+(?:,\d+)? \+(?P<start>\d+)(?:,\d+)? @@")
    LOCK_NAMES = frozenset(
        {
            "package-lock.json",
            "npm-shrinkwrap.json",
            "yarn.lock",
            "pnpm-lock.yaml",
            "poetry.lock",
            "uv.lock",
            "Pipfile.lock",
            "Cargo.lock",
            "Gemfile.lock",
            "composer.lock",
            "go.sum",
        }
    )
    VENDOR_DIRS = frozenset({"vendor", "node_modules", "third_party", "dist", "build"})
    GOLDEN_DIRS = frozenset({"golden", "goldens", "__snapshots__", "fixtures"})
    GENERATED_SUFFIXES = (
        ".min.js",
        ".min.css",
        ".map",
        "_pb2.py",
        "_pb2_grpc.py",
        ".pb.go",
        ".snap",
        ".golden",
    )
    BINARY_SUFFIXES = frozenset(
        {
            ".png",
            ".jpg",
            ".jpeg",
            ".gif",
            ".webp",
            ".ico",
            ".pdf",
            ".zip",
            ".gz",
            ".whl",
            ".mp3",
            ".wav",
            ".ogg",
            ".mp4",
            ".woff",
            ".woff2",
            ".ttf",
            ".apkg",
            ".ankiaddon",
        }
    )

    def __init__(self, path: str, status: str, patch: str | None) -> None:
        self.path = path
        self.status = status
        self._patch = patch

    @classmethod
    def from_api(cls, item: dict[str, Any]) -> FilePatch:
        """Build from one entry of ``GET /pulls/{n}/files``."""
        return cls(
            item.get("filename") or "", item.get("status") or "", item.get("patch")
        )

    def skip_reason(self) -> str:
        """Why no review request should cover this file; empty when it should be reviewed."""
        path = PurePosixPath(self.path)
        name = path.name
        parts = set(path.parts[:-1])
        if self.status == "removed":
            return "removed"
        if path.suffix.lower() in self.BINARY_SUFFIXES:
            return "binary"
        if not self._patch:
            return "binary or too large to show"
        if name in self.LOCK_NAMES or name.endswith(".lock"):
            return "lock file"
        if parts & self.VENDOR_DIRS:
            return "vendored or built"
        if name.endswith(self.GENERATED_SUFFIXES) or ".generated." in name:
            return "generated"
        if parts & self.GOLDEN_DIRS:
            return "golden or recorded test data"
        return ""

    def hunks(self) -> list[Hunk]:
        """The patch's hunks, each line numbered as in the new file."""
        hunks: list[Hunk] = []
        header = ""
        lines: list[Line] = []
        number = 0
        for raw in (self._patch or "").splitlines():
            found = self.HEADER.match(raw)
            if found:
                if header:
                    hunks.append(Hunk(self.path, header, tuple(lines)))
                header, lines, number = raw, [], int(found["start"])
                continue
            if not header or raw.startswith("\\"):
                continue  # before the first hunk, or "\ No newline at end of file"
            sign, text = (raw[:1] or " "), raw[1:]
            if sign == "-":
                lines.append((None, "-", text))
            else:
                lines.append((number, "+" if sign == "+" else " ", text))
                number += 1
        if header:
            hunks.append(Hunk(self.path, header, tuple(lines)))
        return hunks
