"""Tests for ``AnkiLauncher``: the last guard, inside Anki's own interpreter."""

from __future__ import annotations

import socket
import sys
import types

import pytest

from omnia.plugins.general.word_lookup.server.listener import LookupService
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


class TestTheMaintainersPorts:
    def test_a_fixed_port_is_never_taken(self, monkeypatch):
        monkeypatch.setattr(socket.socket, "bind", socket.socket.bind)
        with socket.socket() as free:
            free.bind(("127.0.0.1", 0))
            wanted = free.getsockname()[1]

        AnkiLauncher.leave_fixed_ports()

        with socket.socket() as trial:
            trial.bind(("127.0.0.1", wanted))
            assert trial.getsockname()[1] not in (0, wanted)

    def test_word_lookup_serves_elsewhere_and_says_its_own(self, monkeypatch):
        monkeypatch.setattr(socket.socket, "bind", socket.socket.bind)
        AnkiLauncher.leave_fixed_ports()
        service = LookupService(lambda _word, _client: {}, port=8766)

        assert service.start()
        try:
            assert service.port == 8766
            assert service._server.server_address[1] != 8766
        finally:
            service.stop()
