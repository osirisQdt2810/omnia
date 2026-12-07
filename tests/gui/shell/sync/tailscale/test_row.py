"""Tests for the Tailscale row: what each state says, and the one action it offers.

The row exists so a learner never has to read about networking, so most of these are about the
words: which step is missing, what pressing the button will ask of them, and that none of it is
needed on the same network.
"""

from __future__ import annotations

import pytest

from omnia.core.language import i18n
from omnia.core.language.i18n import Text
from omnia.core.sync.tailscale import (
    CONNECTED,
    NOT_CONNECTED,
    NOT_INSTALLED,
    TailscaleStatus,
)
from omnia.gui.shell.sync.document import PanelState, build_sync_html
from omnia.gui.shell.sync.tailscale import TailscaleRow


def _status(state: str, platform: str = "darwin", app: str = "") -> TailscaleStatus:
    installed = state != NOT_INSTALLED
    return TailscaleStatus(state=state, platform=platform, app=app, installed=installed)


class TestCheckingAndFailing:
    def test_before_the_detector_answers_it_claims_nothing(self):
        page = TailscaleRow().html()

        assert "Checking Tailscale" in page
        assert "data-mesh" not in page

    def test_a_failed_detection_says_so_and_keeps_check_again(self):
        page = TailscaleRow(note=Text("Could not check.", "x"), failed=True).html()

        assert "Checking Tailscale" not in page
        assert 'class="sync-warn"' in page and "Could not check." in page
        assert 'data-mesh="check"' in page


class TestNotInstalled:
    @pytest.mark.parametrize("platform", ["darwin", "win32"])
    def test_it_offers_to_install_tailscale(self, platform):
        page = TailscaleRow(status=_status(NOT_INSTALLED, platform)).html()

        assert 'data-state="not_installed"' in page
        assert 'data-mesh="install"' in page
        assert "Install Tailscale" in page
        assert "same account on both" in page

    def test_windows_says_the_installer_asks_for_permission(self):
        page = TailscaleRow(status=_status(NOT_INSTALLED, "win32")).html()

        assert "cannot install silently" in page
        assert "may make changes" in page

    def test_macos_says_which_permissions_it_asks_for(self):
        page = TailscaleRow(status=_status(NOT_INSTALLED, "darwin")).html()

        assert "system extension and VPN configuration" in page

    def test_linux_opens_the_install_page_and_says_why(self):
        page = TailscaleRow(status=_status(NOT_INSTALLED, "linux")).html()

        assert "Open install page" in page
        assert "Install Tailscale" not in page
        assert "no file to download" in page

    def test_a_download_in_flight_disables_the_button(self):
        page = TailscaleRow(status=_status(NOT_INSTALLED, "win32"), busy=True).html()

        assert 'data-mesh="install" disabled>Downloading…' in page

    def test_it_says_it_is_not_needed_on_the_same_network(self):
        page = TailscaleRow(status=_status(NOT_INSTALLED)).html()

        assert "Not needed on the same network" in page


class TestInstalledNotConnected:
    def test_it_offers_to_open_the_app_and_says_how_to_sign_in(self):
        page = TailscaleRow(
            status=_status(NOT_CONNECTED, "darwin", app="/Applications/Tailscale.app")
        ).html()

        assert 'data-mesh="open"' in page
        assert "Open Tailscale" in page
        assert "menu bar" in page
        assert "same account on both computers" in page
        assert "Not needed on the same network" in page

    def test_with_no_app_to_open_it_only_says_how_to_sign_in(self):
        page = TailscaleRow(status=_status(NOT_CONNECTED, "linux")).html()

        assert 'data-mesh="open"' not in page
        assert "sudo tailscale up" in page
        assert 'data-mesh="check"' in page


class TestConnected:
    def test_it_says_the_id_works_from_any_network_and_offers_nothing(self):
        page = TailscaleRow(status=_status(CONNECTED)).html()

        assert 'class="sync-ok"' in page
        assert "your ID works from any network" in page
        assert "data-mesh" not in page
        assert "Not needed" not in page


class TestReachableWithoutTailscale:
    """A mesh-range address with no Tailscale on disk: possible, and not proof of Tailscale."""

    def test_it_claims_nothing_and_keeps_a_next_step(self):
        status = TailscaleStatus(state=CONNECTED, platform="win32", installed=False)

        page = TailscaleRow(status=status).html()

        assert 'data-state="reachable"' in page
        assert "Connected through Tailscale" not in page
        assert "Tailscale was not found" in page
        assert 'data-mesh="install"' in page and 'data-mesh="check"' in page


class TestNotes:
    def test_a_step_done_is_green_and_a_failure_orange(self):
        done = TailscaleRow(
            status=_status(NOT_INSTALLED), note="The installer is open."
        )
        failed = TailscaleRow(
            status=_status(NOT_INSTALLED), note="Could not download.", failed=True
        )

        assert '<p class="sync-ok" id="sync-mesh-note">The installer is open.' in (
            done.html()
        )
        assert '<p class="sync-warn" id="sync-mesh-note">Could not download.' in (
            failed.html()
        )

    def test_the_note_is_escaped(self):
        page = TailscaleRow(status=_status(NOT_INSTALLED), note="<b>x</b>").html()

        assert "&lt;b&gt;x&lt;/b&gt;" in page


class TestOnThePage:
    def test_the_row_sits_in_this_computers_half(self):
        row = TailscaleRow(status=_status(CONNECTED)).html()

        page = build_sync_html(PanelState(), dark=False, tailscale_row=row)

        this_half = page.split("Máy tính kia")[0].split("The other computer")[0]
        assert 'id="sync-mesh"' in this_half

    def test_it_is_drawn_in_vietnamese(self):
        i18n.set_language("vi")

        page = TailscaleRow(status=_status(NOT_INSTALLED, "win32")).html()

        assert "Cài Tailscale" in page
        assert "Không cần khi cùng một mạng" in page
