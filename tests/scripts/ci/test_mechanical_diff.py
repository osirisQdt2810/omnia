"""Tests for the mechanical-file classification (:class:`MechanicalDiff`).

A mechanical file is one no Claude reviewer reads, so the property that matters most is that
the rule stays strict: one real code line, anywhere in the file, makes it a review file. Each
patch here is built with :mod:`difflib` in ``git diff -U0`` shape, so no git is needed.
"""

from __future__ import annotations

import difflib

import pytest

from scripts.ci.mechanical_diff import MechanicalDiff, PatchParser


def _section(old_path: str, new_path: str, old: str, new: str) -> str:
    """Return one file's ``git diff -M -U0`` section turning ``old`` into ``new``."""
    header = [f"diff --git a/{old_path} b/{new_path}"]
    if old_path != new_path:
        header += [
            "similarity index 90%",
            f"rename from {old_path}",
            f"rename to {new_path}",
        ]
    header.append("index 1111111..2222222 100644")
    body = list(
        difflib.unified_diff(
            old.splitlines(),
            new.splitlines(),
            f"a/{old_path}",
            f"b/{new_path}",
            n=0,
            lineterm="",
        )
    )
    return "\n".join(header + body) + "\n"


def _mechanical(old: str, new: str, old_path="pkg/a.py", new_path="pkg/a.py") -> bool:
    """Return whether the change from ``old`` to ``new`` is classified mechanical."""
    sources = {(MechanicalDiff.OLD, old_path): old, (MechanicalDiff.NEW, new_path): new}
    patch = _section(old_path, new_path, old, new)
    found = MechanicalDiff(patch).mechanical(
        lambda side, path: sources.get((side, path))
    )
    return new_path in found


BASE = '''"""Helpers for :mod:`omnia.core.config` (``core/config/models.py``)."""

from __future__ import annotations

import json
from omnia.core.config import (
    ConfigLoader,
    ConfigRepository,
)

# Built on omnia.core.config.models.
LIMIT = 3


def load(path):
    """Read ``path`` with :class:`omnia.core.config.ConfigLoader`."""
    return ConfigLoader(json.loads(path), LIMIT)  # see omnia.core.config
'''


class TestMechanical:
    def test_a_pure_rename_is_mechanical(self):
        patch = (
            "diff --git a/old/x.md b/new/x.md\n"
            "similarity index 100%\n"
            "rename from old/x.md\n"
            "rename to new/x.md\n"
        )
        found = MechanicalDiff(patch).mechanical(lambda side, path: None)
        assert found == {"old/x.md", "new/x.md"}

    def test_an_import_only_change_is_mechanical(self):
        new = BASE.replace("import json\n", "import json\nimport os\n").replace(
            "from omnia.core.config import (",
            "from omnia.core.components.config import (",
        )
        assert _mechanical(BASE, new)

    def test_a_parenthesised_import_continuation_is_mechanical(self):
        new = BASE.replace(
            "    ConfigRepository,\n", "    ConfigRepository,\n    ConfigStore,\n"
        )
        assert _mechanical(BASE, new)

    def test_a_docstring_path_only_change_is_mechanical(self):
        new = BASE.replace(
            "omnia.core.config` (``core/config/models.py``)",
            ("omnia.core.components.config` (``core/components/config/models.py``)"),
        ).replace(
            ":class:`omnia.core.config.ConfigLoader`", ":class:`omnia.x.y.ConfigLoader`"
        )
        assert _mechanical(BASE, new)

    def test_a_comment_path_only_change_is_mechanical(self):
        new = BASE.replace(
            "# Built on omnia.core.config.models.", "# Built on omnia.a.b.models."
        )
        new = new.replace("# see omnia.core.config", "# see omnia.a.b")
        assert _mechanical(BASE, new)

    def test_a_renamed_file_with_import_changes_marks_both_paths(self):
        new = BASE.replace(
            "from omnia.core.config import (", "from omnia.a.config import ("
        )
        sources = {
            (MechanicalDiff.OLD, "pkg/a.py"): BASE,
            (MechanicalDiff.NEW, "pkg/b.py"): new,
        }
        patch = _section("pkg/a.py", "pkg/b.py", BASE, new)
        found = MechanicalDiff(patch).mechanical(
            lambda side, path: sources.get((side, path))
        )
        assert found == {"pkg/a.py", "pkg/b.py"}

    def test_a_free_blank_line_is_mechanical(self):
        assert _mechanical(BASE, BASE.replace("LIMIT = 3\n", "LIMIT = 3\n\n"))


class TestReview:
    @pytest.mark.parametrize(
        ("before", "after"),
        [
            # One real code line among import changes.
            ("LIMIT = 3", "LIMIT = 4"),
            # A path in a string literal is code: importlib, mock.patch, ...
            ("return ConfigLoader(json.loads(path), LIMIT)", 'return "omnia.x.y"'),
            # A comment whose code before the "#" changed.
            ("LIMIT)  # see omnia.core.config", "LIMIT + 1)  # see omnia.a.b"),
            # A docstring change that is not a path.
            ("Read ``path`` with", "Parse ``path`` with"),
            # A code line made into a comment.
            ("LIMIT = 3", "# LIMIT = 3"),
        ],
    )
    def test_a_real_line_change_is_review(self, before, after):
        new = BASE.replace(before, after).replace(
            "from omnia.core.config import (", "from omnia.a.config import ("
        )
        assert not _mechanical(BASE, new)

    def test_a_statement_sharing_an_import_line_is_review(self):
        old = "import os\nif os.sep: import json\n"
        assert not _mechanical(old, "import os\nif not os.sep: import json\n")
        assert not _mechanical("import os\n", "import os; os.remove('x')\n")

    def test_a_blank_line_inside_a_string_is_review(self):
        old = 'SQL = """\nselect 1\n"""\n'
        assert not _mechanical(old, 'SQL = """\nselect 1\n\n"""\n')

    def test_a_renamed_file_with_a_code_change_is_review_on_both_paths(self):
        new = BASE.replace("LIMIT = 3", "LIMIT = 4")
        sources = {
            (MechanicalDiff.OLD, "pkg/a.py"): BASE,
            (MechanicalDiff.NEW, "pkg/b.py"): new,
        }
        patch = _section("pkg/a.py", "pkg/b.py", BASE, new)
        assert (
            MechanicalDiff(patch).mechanical(lambda s, p: sources.get((s, p))) == set()
        )

    def test_a_non_python_change_is_review(self):
        old, new = "see core/config\n", "see core/components/config\n"
        assert not _mechanical(old, new, "docs/a.md", "docs/a.md")

    def test_an_unparseable_or_unreadable_source_is_review(self):
        assert not _mechanical("import os\ndef (:\n", "import sys\ndef (:\n")
        patch = _section("pkg/a.py", "pkg/a.py", "import os\n", "import sys\n")
        assert MechanicalDiff(patch).mechanical(lambda side, path: None) == set()

    def test_a_hunk_that_does_not_match_the_source_is_review(self):
        patch = _section("pkg/a.py", "pkg/a.py", "import os\n", "import sys\n")
        sources = {MechanicalDiff.OLD: "import os\n", MechanicalDiff.NEW: "x = 1\n"}
        assert (
            MechanicalDiff(patch).mechanical(lambda side, path: sources[side]) == set()
        )

    @pytest.mark.parametrize(
        "header",
        [
            "new file mode 100644",
            "deleted file mode 100644",
            "old mode 100644\nnew mode 100755",
        ],
    )
    def test_an_added_deleted_or_mode_changed_file_is_review(self, header):
        patch = f"diff --git a/x.py b/x.py\n{header}\n"
        assert MechanicalDiff(patch).mechanical(lambda side, path: "") == set()

    def test_a_binary_rename_with_changes_is_review(self):
        patch = (
            "diff --git a/a.png b/b.png\nsimilarity index 80%\nrename from a.png\n"
            "rename to b.png\nindex 1..2 100644\nBinary files a/a.png and b/b.png differ\n"
        )
        assert MechanicalDiff(patch).mechanical(lambda side, path: None) == set()


class TestPatchParser:
    def test_a_removed_dash_dash_line_is_content_not_a_header(self):
        patch = (
            "diff --git a/x.py b/x.py\nindex 1..2 100644\n--- a/x.py\n+++ b/x.py\n"
            "@@ -1 +1 @@\n--- a comment\n+-- b comment\n\\ No newline at end of file\n"
        )
        (file,) = PatchParser.parse(patch)
        assert file.path == "x.py"
        assert (file.hunks[0].removed, file.hunks[0].added) == (
            ["-- a comment"],
            ["-- b comment"],
        )

    def test_a_mode_change_is_named_by_its_header(self):
        (file,) = PatchParser.parse(
            "diff --git a/a b.py b/a b.py\nold mode 1\nnew mode 2\n"
        )
        assert (file.path, file.structural) == ("a b.py", True)
