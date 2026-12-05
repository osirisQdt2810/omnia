"""Copying a sample's user tools into ``user_files/tools`` without clobbering the user's.

A user tool is a file the user may have edited by hand. The rule under test: the library
writes without asking only when it can PROVE the file is not the user's work (absent, already
identical, or exactly what the library itself wrote last time); anything else needs a yes, and
a yes still leaves the old file beside the new one.
"""

from __future__ import annotations

import pytest

from omnia.plugins.samples.sample_library.services.tools import (
    ToolChange,
    UserToolFolder,
    fingerprint,
)

SAMPLE = {"say-it": "NEW = 2\n"}


@pytest.fixture()
def folder(tmp_path):
    return UserToolFolder(tmp_path / "tools")


def _put(folder, slug, text):
    folder.directory.mkdir(parents=True, exist_ok=True)
    folder.path_for(slug).write_text(text, encoding="utf-8")


def _change(folder, installed=None):
    [action] = folder.plan(SAMPLE, installed or {})
    return action.change


class TestPlanning:
    def test_an_absent_tool_is_new(self, folder):
        assert _change(folder) is ToolChange.NEW

    def test_an_identical_tool_is_the_same(self, folder):
        _put(folder, "say-it", "NEW = 2\n")

        assert _change(folder) is ToolChange.SAME

    def test_the_librarys_own_untouched_copy_is_an_update(self, folder):
        _put(folder, "say-it", "OLD = 1\n")

        assert (
            _change(folder, {"say-it": fingerprint("OLD = 1\n")}) is ToolChange.UPDATE
        )

    def test_an_edited_tool_is_a_conflict(self, folder):
        _put(folder, "say-it", "OLD = 1  # my fix\n")

        assert (
            _change(folder, {"say-it": fingerprint("OLD = 1\n")}) is ToolChange.CONFLICT
        )

    def test_a_tool_the_library_never_wrote_is_a_conflict(self, folder):
        _put(folder, "say-it", "MINE = 0\n")

        assert _change(folder) is ToolChange.CONFLICT

    def test_a_file_that_is_not_utf8_is_protected_as_a_conflict(self, folder):
        folder.directory.mkdir(parents=True)
        folder.path_for("say-it").write_bytes(b"\xff\xfe binary")

        assert _change(folder) is ToolChange.CONFLICT

    def test_a_slug_that_would_leave_the_folder_is_refused(self, folder):
        with pytest.raises(ValueError, match="not a usable tool name"):
            folder.path_for("../escape")


class TestApplying:
    def test_new_and_update_are_written(self, folder):
        _put(folder, "old", "OLD\n")
        sources = {"say-it": "A\n", "old": "B\n"}
        actions = folder.plan(sources, {"old": fingerprint("OLD\n")})

        result = folder.apply(actions, sources)

        assert sorted(result.written) == ["old", "say-it"]
        assert folder.read("old") == "B\n"
        assert result.backups == {}

    def test_a_conflict_is_kept_unless_the_user_says_replace(self, folder):
        _put(folder, "say-it", "MINE\n")

        result = folder.apply(folder.plan(SAMPLE, {}), SAMPLE)

        assert result.kept == ["say-it"]
        assert folder.read("say-it") == "MINE\n"

    def test_a_replaced_conflict_leaves_a_backup_smart_notes_never_loads(self, folder):
        _put(folder, "say-it", "MINE\n")

        result = folder.apply(folder.plan(SAMPLE, {}), SAMPLE, replace={"say-it"})

        backup = result.backups["say-it"]
        assert folder.read("say-it") == "NEW = 2\n"
        assert backup.name == "say-it.py.bak"
        assert backup.read_text(encoding="utf-8") == "MINE\n"
        # The loader reads *.py: a backup must never register as a second tool.
        assert sorted(p.name for p in folder.directory.glob("*.py")) == ["say-it.py"]

    def test_an_older_backup_is_never_overwritten(self, folder):
        _put(folder, "say-it", "FIRST\n")
        (folder.directory / "say-it.py.bak").write_text("EARLIER\n", encoding="utf-8")

        result = folder.apply(folder.plan(SAMPLE, {}), SAMPLE, replace={"say-it"})

        assert result.backups["say-it"].name == "say-it.py.bak2"
        assert (folder.directory / "say-it.py.bak").read_text() == "EARLIER\n"

    def test_the_record_remembers_only_files_that_now_hold_the_samples_text(
        self, folder
    ):
        _put(folder, "kept", "MINE\n")
        sources = {"kept": "S1\n", "same": "S2\n", "new": "S3\n"}
        _put(folder, "same", "S2\n")

        result = folder.apply(folder.plan(sources, {}), sources)

        assert result.installed_fingerprints(sources) == {
            "new": fingerprint("S3\n"),
            "same": fingerprint("S2\n"),
        }

    def test_a_write_that_fails_is_reported_not_raised(self, folder, tmp_path):
        blocker = tmp_path / "tools"
        blocker.write_text("a FILE where the folder should be")

        result = folder.apply(folder.plan(SAMPLE, {}), SAMPLE)

        assert "say-it" in result.failed
        assert result.written == []
