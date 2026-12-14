"""Tests for one changed file parsed into numbered hunks (:class:`FilePatch`, :class:`Hunk`)."""

from __future__ import annotations

import pytest
from review_gate.sources.models.diff.patch import FilePatch

from tests.scripts.ci.review_gate.fakes import PATCH, PATH


class TestTheHunks:
    def test_lines_carry_their_new_file_number_and_removed_ones_none(self):
        (hunk,) = FilePatch(PATH, "modified", PATCH).hunks()
        rendered = hunk.render().splitlines()
        assert rendered[0].startswith("@@ -1,6 +1,14 @@")
        assert rendered[1] == "    1   import sqlite3"
        assert rendered[2] == "    2 + import subprocess"
        assert rendered[5].startswith("      - ")  # the removed line: no number

    def test_only_added_and_context_lines_are_commentable(self):
        (hunk,) = FilePatch(PATH, "modified", PATCH).hunks()
        assert hunk.commentable == frozenset(range(1, 15))

    def test_several_hunks_restart_their_numbering(self):
        patch = "@@ -1,2 +1,2 @@\n a\n+b\n@@ -40,1 +40,2 @@\n c\n+d\n\\ No newline at end of file"
        first, second = FilePatch(PATH, "modified", patch).hunks()
        assert first.commentable == {1, 2}
        assert second.commentable == {40, 41}

    def test_a_hunk_too_big_is_cut_into_windows_that_keep_their_numbers(self):
        patch = "@@ -1,1 +1,40 @@\n" + "\n".join(f"+line {n:02}" for n in range(40))
        (hunk,) = FilePatch(PATH, "added", patch).hunks()
        windows = hunk.windows(200)
        assert len(windows) > 1
        assert windows[0].header.endswith(f"(part 1/{len(windows)})")
        assert set().union(*(w.commentable for w in windows)) == set(range(1, 41))


class TestWhatIsSkipped:
    @pytest.mark.parametrize(
        ("path", "status", "patch", "why"),
        [
            ("app/gone.py", "removed", "@@ -1 +0,0 @@\n-x", "removed"),
            ("docs/shot.png", "added", None, "binary"),
            ("data/huge.json", "modified", None, "binary or too large to show"),
            ("web/package-lock.json", "modified", "@@", "lock file"),
            ("uv.lock", "modified", "@@", "lock file"),
            ("vendor/universal/lib.py", "modified", "@@", "vendored or built"),
            ("web/node_modules/x/index.js", "added", "@@", "vendored or built"),
            ("proto/api_pb2.py", "modified", "@@", "generated"),
            ("web/app.min.js", "modified", "@@", "generated"),
            ("tests/golden/out.txt", "modified", "@@", "golden or recorded test data"),
            (
                ".github/actions/x/fixtures/a.json",
                "added",
                "@@",
                "golden or recorded test data",
            ),
        ],
    )
    def test_a_file_no_review_should_spend_a_request_on(self, path, status, patch, why):
        assert FilePatch(path, status, patch).skip_reason() == why

    def test_source_code_is_reviewed(self):
        assert FilePatch(PATH, "modified", PATCH).skip_reason() == ""

    def test_it_reads_the_files_api(self):
        patch = FilePatch.from_api(
            {"filename": PATH, "status": "added", "patch": PATCH}
        )
        assert (patch.path, patch.status, len(patch.hunks())) == (PATH, "added", 1)
