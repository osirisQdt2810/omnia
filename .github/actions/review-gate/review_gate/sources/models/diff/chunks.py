"""A PR's diff split into requests that fit one provider (:class:`ChunkPlanner`, :class:`ReviewChunk`).

Hunks are packed in file order into chunks of at most ``budget`` characters; a hunk larger
than the budget is cut into windows (:meth:`Hunk.windows`). Every chunk knows which lines of
which files it shows, so a finding outside them is dropped (:meth:`ReviewChunk.commentable`).

Pure: stdlib only, no I/O.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass

from review_gate.sources.models.diff.patch import FilePatch, Hunk


@dataclass(frozen=True)
class ReviewChunk:
    """The hunks one request reviews."""

    hunks: tuple[Hunk, ...]

    @property
    def paths(self) -> tuple[str, ...]:
        """The files the chunk shows, in order, each once."""
        return tuple(dict.fromkeys(hunk.path for hunk in self.hunks))

    def commentable(self, path: str) -> frozenset[int]:
        """The lines of ``path`` this chunk shows that an inline comment may sit on."""
        lines: set[int] = set()
        for hunk in self.hunks:
            if hunk.path == path:
                lines |= hunk.commentable
        return frozenset(lines)

    def render(self) -> str:
        """The chunk as the model reads it: a ``### File:`` heading, then its hunks."""
        blocks = []
        for path in self.paths:
            body = "\n".join(h.render() for h in self.hunks if h.path == path)
            blocks.append(f"### File: {path}\n{body}")
        return "\n\n".join(blocks)


class ChunkPlanner:
    """Packs reviewable hunks into chunks of at most ``budget`` characters."""

    #: What a file heading costs in a chunk (``### File: <path>`` and blank lines).
    HEADING = 16

    def __init__(self, budget: int) -> None:
        self.budget = max(budget, 500)

    def plan(self, patches: Iterable[FilePatch]) -> list[ReviewChunk]:
        """Return the chunks covering every hunk of ``patches``, in order."""
        chunks: list[ReviewChunk] = []
        current: list[Hunk] = []
        size = 0
        for hunk in self._pieces(patches):
            cost = len(hunk.render()) + 1
            if not current or current[-1].path != hunk.path:
                cost += len(hunk.path) + self.HEADING
            if current and size + cost > self.budget:
                chunks.append(ReviewChunk(tuple(current)))
                current, size = [], len(hunk.path) + self.HEADING
                cost = len(hunk.render()) + 1
            current.append(hunk)
            size += cost
        if current:
            chunks.append(ReviewChunk(tuple(current)))
        return chunks

    def _pieces(self, patches: Iterable[FilePatch]) -> list[Hunk]:
        room = self.budget - self.HEADING - 200
        pieces: list[Hunk] = []
        for patch in patches:
            for hunk in patch.hunks():
                pieces += hunk.windows(room)
        return pieces
