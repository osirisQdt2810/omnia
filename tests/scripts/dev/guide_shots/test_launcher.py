"""Tests for ``AnkiLauncher``: the last guard, inside Anki's own interpreter."""

from __future__ import annotations

import sys
import types

import pytest

from scripts.dev.guide_shots.launcher import MARKER, AnkiLauncher


class TestTheLauncher:
    def test_a_base_the_harness_did_not_make_is_refused(self, tmp_path):
        """Checked before ``aqt`` is imported, so it holds wherever the launcher runs."""
        with pytest.raises(SystemExit, match="not a guide-shots scratch base"):
            AnkiLauncher(tmp_path, "Guide shots").seed()

    def test_the_marker_is_a_plain_file_name(self):
        assert "/" not in MARKER and MARKER.startswith(".")


class TestItsTempFolder:
    def test_it_never_shares_ankis(self, tmp_path, monkeypatch):
        """The shared one is deleted whole by any Anki that exits."""
        import anki

        utils = types.ModuleType("anki.utils")
        monkeypatch.setitem(sys.modules, "anki.utils", utils)
        monkeypatch.setattr(anki, "utils", utils, raising=False)

        folder = AnkiLauncher(tmp_path / "base", "P").own_temp_folder()

        assert folder == tmp_path / "anki_temp" and utils._tmpdir == str(folder)
