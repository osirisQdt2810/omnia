"""The tools saved on this computer are rewritten once, each backed up, and a marker says so."""

from __future__ import annotations

import json

import pytest

from omnia.plugins.intelligence.smart_notes.toolbox.imports.migration import (
    ToolImportMigration,
)
from omnia.plugins.intelligence.smart_notes.toolbox.imports.rewriter import (
    ImportRewriter,
)

OLD = "# omnia-user-tool: {}\nfrom omnia.old.notes import text\n"
NEW = "# omnia-user-tool: {}\nfrom omnia.new.notes import text\n"


@pytest.fixture()
def folders(tmp_path):
    tools = tmp_path / "user_files" / "tools"
    tools.mkdir(parents=True)
    return tools, tmp_path / "user_files" / "migrations"


def _migration(folders) -> ToolImportMigration:
    tools, marker = folders
    rewriter = ImportRewriter({"omnia.old.notes": "omnia.new.notes"}, {})
    return ToolImportMigration(tools, marker, rewriter)


class TestTheRewrite:
    def test_a_legacy_tool_is_rewritten_and_its_original_kept(self, folders):
        tools, _ = folders
        (tools / "say-it.py").write_text(OLD, encoding="utf-8")

        report = _migration(folders).run()

        assert (tools / "say-it.py").read_text(encoding="utf-8") == NEW
        assert (tools / "say-it.py.bak-imports").read_text(encoding="utf-8") == OLD
        assert list(report.rewritten) == ["say-it"]

    def test_an_older_backup_is_never_overwritten(self, folders):
        tools, _ = folders
        (tools / "say-it.py").write_text(OLD, encoding="utf-8")
        (tools / "say-it.py.bak-imports").write_text("# older\n", encoding="utf-8")

        _migration(folders).run()

        assert (tools / "say-it.py.bak-imports").read_text() == "# older\n"
        assert (tools / "say-it.py.bak-imports2").read_text(encoding="utf-8") == OLD

    def test_a_current_tool_is_left_alone_with_no_backup(self, folders):
        tools, _ = folders
        (tools / "fresh.py").write_text(NEW, encoding="utf-8")

        report = _migration(folders).run()

        assert report.rewritten == {}
        assert sorted(p.name for p in tools.iterdir()) == ["fresh.py"]

    def test_a_tool_that_does_not_parse_is_skipped_and_recorded(self, folders):
        tools, marker = folders
        (tools / "broken.py").write_text("from omnia.old.notes import (\n")

        report = _migration(folders).run()

        assert "broken" in report.skipped
        written = json.loads((marker / ToolImportMigration.MARKER).read_text())
        assert "broken" in written["skipped"]


class TestOnce:
    def test_the_marker_stops_a_second_run(self, folders):
        tools, marker = folders
        migration = _migration(folders)
        migration.run()
        (tools / "late.py").write_text(OLD, encoding="utf-8")

        assert migration.run() is None
        assert (tools / "late.py").read_text(encoding="utf-8") == OLD
        assert (marker / ToolImportMigration.MARKER).is_file()

    def test_a_failed_write_leaves_no_marker_so_it_runs_again(
        self, folders, monkeypatch
    ):
        tools, marker = folders
        (tools / "locked.py").write_text(OLD, encoding="utf-8")

        def refuse(*_args, **_kwargs):
            raise PermissionError("the file is in use")

        monkeypatch.setattr(
            "omnia.plugins.intelligence.smart_notes.toolbox.imports.migration.os.replace",
            refuse,
        )
        report = _migration(folders).run()

        assert "locked" in report.failed
        assert not (marker / ToolImportMigration.MARKER).exists()

    def test_no_tools_folder_still_finishes(self, tmp_path):
        migration = ToolImportMigration(tmp_path / "none", tmp_path / "migrations")

        assert migration.run() is not None
        assert migration.done
