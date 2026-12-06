"""Tests for ``CannedSync``: the Sync pane's world, canned and the same on every machine.

The IDs are folded from canned addresses, so a picture never carries the real one; the other
computer's ID must still be one the pane accepts, and its inventory one the picker can read.
"""

from __future__ import annotations

from omnia.core.sync import Inventory, parse_machine_id, parse_passcode
from omnia.core.sync.tailscale import CONNECTED, NOT_INSTALLED
from scripts.dev.guide_shots.driver.fakes import CannedSync
from scripts.dev.guide_shots.driver.fakes.sync import (
    DEFAULT_INVENTORY,
    _CannedClient,
    _CannedDetector,
    _CannedSharing,
)


class TestTheCannedWorld:
    def test_the_other_computers_numbers_are_ones_the_pane_accepts(self):
        peer_id, code = CannedSync.peer()

        host, _port = parse_machine_id(peer_id)

        assert host == "192.168.1.30"
        assert parse_passcode(code) == "135792468"

    def test_a_mesh_address_appears_only_when_tailscale_is_connected(self):
        sync = CannedSync(manager=None)

        assert sync.addresses() == ["192.168.1.20"]
        sync._tailscale = CONNECTED
        assert sync.addresses()[0].startswith("100.")

    def test_the_detector_answers_the_shots_state(self):
        sync = CannedSync(manager=None)
        sync._tailscale = NOT_INSTALLED

        missing = _CannedDetector(sync).detect()
        sync._tailscale = CONNECTED
        connected = _CannedDetector(sync).detect()

        assert (missing.installed, missing.connected) == (False, False)
        assert connected.through_tailscale and connected.mesh_address

    def test_sharing_opens_nothing_and_says_it_is_on(self):
        sharing = _CannedSharing()

        assert sharing.start(object(), object(), object()) is True
        assert sharing.running()
        sharing.stop()
        assert not sharing.running()

    def test_the_default_inventory_reads_as_a_real_one(self):
        inventory = _CannedClient(CannedSync(manager=None)).inventory()

        assert isinstance(inventory, Inventory)
        assert inventory.machine == DEFAULT_INVENTORY["machine"]
        assert {deck.name for deck in inventory.decks} >= {"English", "Python"}
