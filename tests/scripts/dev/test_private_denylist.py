"""Tests for the private-denylist pre-commit hook (:mod:`scripts.dev.private_denylist`)."""

from __future__ import annotations

import subprocess

import pytest

from scripts.dev.private_denylist import DENYLIST, PrivateDenylist, main

_DIFF = """\
diff --git a/tests/test_x.py b/tests/test_x.py
--- a/tests/test_x.py
+++ b/tests/test_x.py
@@ -3 +3 @@ def test():
-    name = "Zebracorn"
+    name = "work"
@@ -10,0 +11,2 @@ def test():
+    host = "box.zebracorn.example"
+    fine = "zebracorns"
"""


@pytest.fixture
def denylist() -> PrivateDenylist:
    return PrivateDenylist(["zebracorn", "acme-gpu"])


class TestMatches:
    def test_a_listed_word_is_found_in_any_case(self, denylist):
        assert denylist.matches("Ask ZEBRACORN about acme-gpu") == [1, 2]

    def test_only_the_whole_word_counts(self, denylist):
        assert denylist.matches("zebracorns and acme-gpus") == []


class TestStagedDiff:
    def test_only_added_lines_are_read_with_their_new_line_numbers(self, denylist):
        # The removed line held the word: removing it is the fix, not a leak.
        assert denylist.problems_in_diff(_DIFF) == ["tests/test_x.py:11: word #1"]

    def test_a_path_holding_a_word_is_reported(self, denylist):
        # A rename or a binary file adds no line, so the path is checked on its own.
        paths = ["docs/acme-gpu/notes.md", "docs/plain/logo.png"]

        assert denylist.problems_in_paths(paths) == [
            "docs/acme-gpu/notes.md: the path has word #2"
        ]


class TestCommitMessage:
    def test_a_message_line_with_a_word_is_reported_but_git_comments_are_not(
        self, denylist
    ):
        message = "fix: rename\n\n# zebracorn in a git comment\nBody names acme-gpu.\n"

        assert denylist.problems_in_message(message) == [
            "commit message line 4: word #2"
        ]


class TestTheList:
    def test_comments_and_blanks_are_skipped(self, tmp_path):
        path = tmp_path / "list.txt"
        path.write_text("# private\n\nzebracorn  # the old name\n", encoding="utf-8")

        assert PrivateDenylist.read(path).matches("a zebracorn") == [1]

    def test_the_main_worktree_list_serves_a_linked_worktree(self, tmp_path):
        main_tree, linked = tmp_path / "main", tmp_path / "linked"
        main_tree.mkdir()
        git = [
            "git",
            "-c",
            "user.name=t",
            "-c",
            "user.email=t@example.com",
            "-c",
            "commit.gpgsign=false",
        ]
        subprocess.run([*git, "init", "-q"], cwd=main_tree, check=True)
        subprocess.run(
            [*git, "commit", "-q", "--allow-empty", "-m", "x"],
            cwd=main_tree,
            check=True,
        )
        subprocess.run(
            [*git, "worktree", "add", "-q", str(linked)], cwd=main_tree, check=True
        )
        (main_tree / DENYLIST).parent.mkdir()
        (main_tree / DENYLIST).write_text("zebracorn\n", encoding="utf-8")

        assert (
            PrivateDenylist.locate(linked).resolve() == (main_tree / DENYLIST).resolve()
        )


class TestMain:
    def test_no_list_means_nothing_to_check(self, tmp_path, monkeypatch):
        monkeypatch.chdir(tmp_path)

        assert main([]) == 0

    def test_a_message_with_a_word_blocks_the_commit_without_printing_it(
        self, tmp_path, monkeypatch, capsys
    ):
        (tmp_path / DENYLIST).parent.mkdir()
        (tmp_path / DENYLIST).write_text("zebracorn\n", encoding="utf-8")
        message = tmp_path / "MSG"
        message.write_text("chore: Zebracorn fixtures\n", encoding="utf-8")
        monkeypatch.chdir(tmp_path)

        assert main([str(message)]) == 1
        assert "zebracorn" not in capsys.readouterr().out.lower()
