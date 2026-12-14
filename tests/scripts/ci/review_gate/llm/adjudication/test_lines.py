"""Tests for whether a later diff changed a finding's lines (:class:`FlaggedLines`)."""

from __future__ import annotations

from review_gate.llm.adjudication.lines import FlaggedLines

PATH = "app/users.py"
#: Rewrites old line 20 and inserts a line after old line 40.
PATCH = """@@ -18,5 +18,5 @@ def find_user(db, name):
 a
 b
-    return db.execute(query)
+    return db.execute(query, (name,))
 c
 d
@@ -39,3 +39,4 @@ def close(db):
 x
 y
+    db.commit()
 z
"""


def files(patch: str | None = PATCH, **item) -> list[dict]:
    return [{"filename": PATH, "status": "modified", "patch": patch, **item}]


class TestFlaggedLines:
    def test_a_rewritten_flagged_line_is_touched(self):
        assert FlaggedLines(PATH, 20, 20).touched_by(files()) is True

    def test_a_change_within_the_hunk_margin_is_touched(self):
        assert FlaggedLines(PATH, 22, 22).touched_by(files()) is True

    def test_an_insertion_inside_the_range_is_touched(self):
        assert FlaggedLines(PATH, 40, 41).touched_by(files()) is True

    def test_a_change_far_from_the_lines_is_not(self):
        assert FlaggedLines(PATH, 30, 31).touched_by(files()) is False

    def test_another_file_changing_is_not(self):
        other = [{"filename": "b.py", "status": "modified", "patch": PATCH}]
        assert FlaggedLines(PATH, 20, 20).touched_by(other) is False
        assert FlaggedLines(PATH, 20, 20).touched_by([]) is False

    def test_a_removed_or_renamed_file_is_touched(self):
        assert FlaggedLines(PATH, 5, 5).touched_by(files(status="removed")) is True
        renamed = [{"filename": "new.py", "previous_filename": PATH, "patch": ""}]
        assert FlaggedLines(PATH, 5, 5).touched_by(renamed) is True

    def test_a_missing_patch_cannot_tell(self):
        assert FlaggedLines(PATH, 20, 20).touched_by(files(None)) is None
