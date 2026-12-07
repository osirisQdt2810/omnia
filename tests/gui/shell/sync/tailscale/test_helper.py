"""Tests for the Tailscale row's glue: what each button does, and what the row says after.

``anki_compat``'s three exits to the world — the background runner, opening a file or a link —
are replaced by recorders; the background runner runs its op inline, so "off the Qt thread" is
checked by asserting the op went THROUGH it with the collection left alone.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Optional

import pytest

from omnia.core.sync.tailscale import (
    CONNECTED,
    NOT_CONNECTED,
    NOT_INSTALLED,
    InstallerError,
    TailscaleStatus,
)
from omnia.core.system import anki_compat
from omnia.core.system.network.pinned_download import DownloadFailedError, RemoteAsset
from omnia.gui.shell.sync.tailscale import TailscaleHelper


class _Detector:
    def __init__(self, status: TailscaleStatus) -> None:
        self.status = status

    def detect(self) -> TailscaleStatus:
        return self.status


class _Installer:
    def __init__(
        self, *, downloadable: bool = True, fail: Optional[Exception] = None
    ) -> None:
        self.downloadable = downloadable
        self.fail = fail
        self.downloads = 0

    def download(self, feedback: Any = None) -> Path:
        self.downloads += 1
        if self.fail is not None:
            raise self.fail
        return Path("/tmp-installers/tailscale-setup-1.0.exe")


class _World:
    """What the helper did to the world: background ops, files and links opened."""

    def __init__(self) -> None:
        self.background: list[dict[str, Any]] = []
        self.opened: list[str] = []
        self.links: list[str] = []


@pytest.fixture
def world(monkeypatch) -> _World:
    seen = _World()

    def run_in_background(op, *, on_success, on_failure=None, **kwargs):
        seen.background.append(kwargs)
        try:
            result = op()
        except (
            Exception
        ) as exc:  # the runner hands a failure to its callback, as QueryOp does
            on_failure(exc)
            return
        on_success(result)

    monkeypatch.setattr(anki_compat, "run_in_background", run_in_background)
    monkeypatch.setattr(
        anki_compat, "open_local_path", lambda p: seen.opened.append(str(p))
    )
    monkeypatch.setattr(anki_compat, "open_external_url", seen.links.append)
    return seen


def _helper(
    state: str = NOT_INSTALLED,
    *,
    platform: str = "win32",
    app: str = "",
    installer: Optional[_Installer] = None,
) -> tuple[TailscaleHelper, list[Optional[TailscaleStatus]]]:
    changes: list[Optional[TailscaleStatus]] = []
    helper = TailscaleHelper(
        changes.append,
        detector=_Detector(TailscaleStatus(state=state, platform=platform, app=app)),
        installer=installer or _Installer(),
    )
    return helper, changes


class TestDetection:
    def test_it_runs_off_the_collection_and_hands_the_page_the_detection(self, world):
        helper, changes = _helper(CONNECTED)

        helper.check()

        assert world.background[-1]["uses_collection"] is False
        assert helper.status is not None and helper.status.state == CONNECTED
        assert changes == [helper.status]

    def test_check_again_clears_the_last_note(self, world):
        helper, _changes = _helper(NOT_CONNECTED)
        helper._row = helper._row.__class__(note="old", failed=True)

        helper.ops()["mesh-check"]({})

        assert helper.row.note == "" and not helper.row.failed

    def test_a_detection_that_raises_says_so_instead_of_checking_forever(self, world):
        helper, changes = _helper()
        helper._detector.detect = lambda: (_ for _ in ()).throw(RuntimeError("boom"))

        helper.check()

        assert helper.row.failed and "see the Omnia log" in helper.row.note
        assert changes == [None]

    def test_a_closed_pane_is_not_redrawn(self, world):
        helper, changes = _helper()
        helper.close()

        helper.check()

        assert changes == []
        assert helper.status is not None  # still remembered for a later redraw


class TestInstall:
    def test_it_downloads_off_the_collection_then_opens_the_installer(self, world):
        installer = _Installer()
        helper, _changes = _helper(installer=installer)

        helper.ops()["mesh-install"]({})

        assert installer.downloads == 1
        assert world.background[-1]["uses_collection"] is False
        assert "downloading Tailscale" in world.background[-1]["label"]
        assert world.opened == [str(Path("/tmp-installers/tailscale-setup-1.0.exe"))]
        assert "The installer is open" in helper.row.note
        assert not helper.row.failed and not helper.row.busy

    def test_a_failed_download_opens_nothing_and_says_why(self, world):
        asset = RemoteAsset("tailscale-setup-1.0.exe", "u", 10, "0" * 64)
        installer = _Installer(fail=DownloadFailedError(asset, "checksum mismatch"))
        helper, _changes = _helper(installer=installer)

        helper.ops()["mesh-install"]({})

        assert world.opened == []
        assert helper.row.failed and "checksum mismatch" in helper.row.note
        assert not helper.row.busy

    def test_a_failure_is_kept_as_a_pair_so_a_language_switch_rewords_it(self, world):
        asset = RemoteAsset("tailscale-setup-1.0.exe", "u", 10, "0" * 64)
        installer = _Installer(fail=DownloadFailedError(asset, "checksum mismatch"))
        helper, _changes = _helper(installer=installer)

        helper.ops()["mesh-install"]({})

        assert "Không tải được" in helper.row.note.vi

    def test_an_installer_that_cannot_be_found_says_why(self, world):
        installer = _Installer(
            fail=InstallerError("Could not find Tailscale's installer")
        )
        helper, _changes = _helper(installer=installer)

        helper.ops()["mesh-install"]({})

        assert helper.row.failed and "Could not find" in helper.row.note

    def test_a_bug_gets_words_not_a_traceback(self, world):
        helper, _changes = _helper(installer=_Installer(fail=KeyError("x")))

        helper.ops()["mesh-install"]({})

        assert helper.row.failed and "see the Omnia log" in helper.row.note

    def test_a_second_press_mid_download_starts_nothing(self, world):
        installer = _Installer()
        helper, _changes = _helper(installer=installer)
        helper._row = helper._row.__class__(busy=True)

        helper.ops()["mesh-install"]({})

        assert installer.downloads == 0

    def test_linux_opens_the_official_install_page_instead(self, world):
        installer = _Installer(downloadable=False)
        helper, _changes = _helper(platform="linux", installer=installer)

        helper.ops()["mesh-install"]({})

        assert world.links == ["https://tailscale.com/download/linux"]
        assert installer.downloads == 0
        assert "install page opened" in helper.row.note


class TestOpen:
    def test_it_opens_the_app_and_says_to_sign_in(self, world):
        helper, _changes = _helper(
            NOT_CONNECTED, platform="darwin", app="/Applications/Tailscale.app"
        )
        helper.check()

        helper.ops()["mesh-open"]({})

        assert world.opened == ["/Applications/Tailscale.app"]
        assert "same account on both computers" in helper.row.note

    def test_with_no_app_it_opens_nothing_and_gives_the_button_back(self, world):
        helper, changes = _helper(NOT_CONNECTED, platform="linux")
        helper.check()

        helper.ops()["mesh-open"]({})

        assert world.opened == []
        assert (
            changes[-1] is None
        )  # the page pushes the row back, re-enabling the button
