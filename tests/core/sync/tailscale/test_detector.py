"""Tests for the Tailscale detector: each platform's answer, from files and addresses alone.

Every touch of the machine is injected, so the Windows answer is tested on macOS and the other
way round — the branch that ships working on the machine it was written on is the one that is
never run anywhere else.
"""

from __future__ import annotations

from typing import Optional

import pytest

from omnia.core.sync import format_machine_id
from omnia.core.sync.tailscale import (
    CONNECTED,
    LINUX,
    MACOS,
    NOT_CONNECTED,
    NOT_INSTALLED,
    WINDOWS,
    TailscaleDetector,
    TailscaleStatus,
    platform_family,
)

_MESH = "100.101.102.103"
_LAN = "192.168.1.40"
_WIN_DIR = "C:\\Program Files\\Tailscale"


def _detector(
    platform: str,
    *,
    files: tuple[str, ...] = (),
    on_path: Optional[str] = None,
    addresses: tuple[str, ...] = (_LAN,),
    environ: Optional[dict[str, str]] = None,
) -> TailscaleDetector:
    return TailscaleDetector(
        platform,
        environ=(
            environ if environ is not None else {"ProgramFiles": "C:\\Program Files"}
        ),
        exists=lambda path: path in files,
        which=lambda name: on_path if name == "tailscale" else None,
        addresses=lambda: list(addresses),
    )


class TestPlatformFamily:
    @pytest.mark.parametrize(
        ("platform", "family"),
        [("win32", WINDOWS), ("darwin", MACOS), ("linux", LINUX), ("freebsd14", LINUX)],
    )
    def test_it_folds_sys_platform_onto_three(self, platform, family):
        assert platform_family(platform) == family


class TestNotInstalled:
    @pytest.mark.parametrize("platform", ["darwin", "win32", "linux"])
    def test_nothing_on_disk_and_no_mesh_address_is_not_installed(self, platform):
        status = _detector(platform).detect()

        assert status.state == NOT_INSTALLED
        assert status.app == ""
        assert status.mesh_address == ""


class TestInstalledNotConnected:
    def test_macos_finds_the_app_in_applications(self):
        status = _detector("darwin", files=("/Applications/Tailscale.app",)).detect()

        assert status.state == NOT_CONNECTED
        assert status.app == "/Applications/Tailscale.app"
        assert status.platform == MACOS
        assert status.installed

    def test_windows_finds_the_tray_app_under_program_files(self):
        tray = _WIN_DIR + "\\tailscale-ipn.exe"

        status = _detector("win32", files=(tray,)).detect()

        assert status.state == NOT_CONNECTED
        assert status.app == tray

    def test_windows_reads_program_files_from_the_environment(self):
        tray = "D:\\Apps\\Tailscale\\tailscale-ipn.exe"

        status = _detector(
            "win32", files=(tray,), environ={"ProgramFiles": "D:\\Apps"}
        ).detect()

        assert status.app == tray

    def test_windows_with_only_the_command_line_is_installed_with_nothing_to_open(self):
        status = _detector("win32", files=(_WIN_DIR + "\\tailscale.exe",)).detect()

        assert status.state == NOT_CONNECTED
        assert status.app == ""

    def test_linux_finds_it_on_path_and_has_no_app_to_open(self):
        status = _detector("linux", on_path="/usr/bin/tailscale").detect()

        assert status.state == NOT_CONNECTED
        assert status.app == ""
        assert status.platform == LINUX
        assert status.installed

    def test_a_tailscale_on_path_does_not_count_on_macos(self):
        # Only Linux looks at PATH: an app launched from Finder does not get a shell's PATH, and
        # a command line without the app has nothing the row could open.
        status = _detector("darwin", on_path="/opt/homebrew/bin/tailscale").detect()

        assert status.state == NOT_INSTALLED


class TestConnected:
    def test_a_mesh_address_is_connected(self):
        status = _detector(
            "darwin",
            files=("/Applications/Tailscale.app",),
            addresses=(_MESH, _LAN),
        ).detect()

        assert status.state == CONNECTED
        assert status.connected
        assert status.mesh_address == _MESH
        assert status.installed and status.through_tailscale

    def test_connected_wins_over_files_it_could_not_find(self):
        # A missing file may only mean it lives somewhere not looked at — the ID still moves to
        # the mesh address, but nothing may be SAID about Tailscale on that evidence alone.
        status = _detector("win32", addresses=(_LAN, _MESH)).detect()

        assert status.state == CONNECTED
        assert status.mesh_address == _MESH
        assert not status.installed
        assert not status.through_tailscale

    def test_it_hands_on_every_address_it_found_for_the_id(self):
        status = _detector("linux", addresses=(_MESH, _LAN)).detect()

        assert status.addresses == (_MESH, _LAN)

    def test_the_addresses_are_probed_once(self):
        calls: list[int] = []

        def probe() -> list[str]:
            calls.append(1)
            return [_MESH]

        TailscaleDetector("linux", which=lambda _n: None, addresses=probe).detect()

        assert calls == [1]


class TestIdOnMesh:
    def test_an_id_built_on_the_mesh_address_is_on_the_mesh(self):
        assert TailscaleStatus.id_on_mesh(format_machine_id(_MESH, 8767))

    def test_an_id_built_on_the_lan_address_is_not(self):
        assert not TailscaleStatus.id_on_mesh(format_machine_id(_LAN, 8767))

    @pytest.mark.parametrize("text", ["", "not an id", "123"])
    def test_an_empty_or_malformed_id_is_not(self, text):
        assert not TailscaleStatus.id_on_mesh(text)
