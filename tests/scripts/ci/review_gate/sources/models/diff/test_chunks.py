"""Tests for the diff packed into requests that fit a provider (:class:`ChunkPlanner`)."""

from __future__ import annotations

from review_gate.sources.models.diff.chunks import ChunkPlanner
from review_gate.sources.models.diff.patch import FilePatch

from tests.scripts.ci.review_gate.fakes import PATCH, PATH


def patch(path: str, lines: int, start: int = 1) -> FilePatch:
    body = "\n".join(
        f"+value_{n} = {n}  # some code on this line" for n in range(lines)
    )
    return FilePatch(path, "added", f"@@ -0,0 +{start},{lines} @@\n{body}")


class TestThePlan:
    def test_small_files_share_one_chunk(self):
        chunks = ChunkPlanner(10_000).plan(
            [FilePatch(PATH, "modified", PATCH), patch("b.py", 5)]
        )
        assert len(chunks) == 1
        assert chunks[0].paths == (PATH, "b.py")
        assert chunks[0].render().startswith(f"### File: {PATH}\n@@")

    def test_files_past_the_budget_start_a_new_chunk(self):
        chunks = ChunkPlanner(1_500).plan([patch("a.py", 20), patch("b.py", 20)])
        assert [c.paths for c in chunks] == [("a.py",), ("b.py",)]
        assert all(len(c.render()) <= 1_500 for c in chunks)

    def test_a_file_bigger_than_the_budget_is_split_by_hunk_windows(self):
        chunks = ChunkPlanner(2_000).plan([patch("big.py", 200)])
        assert len(chunks) > 3
        assert all(c.paths == ("big.py",) for c in chunks)
        assert all(len(c.render()) <= 2_000 for c in chunks)
        covered = set().union(*(c.commentable("big.py") for c in chunks))
        assert covered == set(range(1, 201))

    def test_a_chunk_knows_only_its_own_lines(self):
        (chunk,) = ChunkPlanner(10_000).plan([patch("a.py", 3, start=10)])
        assert chunk.commentable("a.py") == {10, 11, 12}
        assert chunk.commentable("other.py") == frozenset()
