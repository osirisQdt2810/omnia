"""The Sync pane without a network, a second computer or a real address (:class:`CannedSync`).

The pane is real; what it reads about the world is canned, on the names its page module and the
identity module bind (the same seams their tests use):

* **this computer's addresses**: a private LAN address, plus a mesh address when Tailscale is
  "connected". The ID is folded from them, so it is the same on every machine that takes the
  picture and never encodes the real one;
* **Tailscale**: the row's detector answers the shot's ``tailscale`` state;
* **the sharing socket**: switched "on" opens nothing; a shot with ``sharing`` opens on it;
* **the access code**: a fixed one, minted for the scratch profile;
* **the other computer**: a ``sync_connect`` step types a valid canned ID and code and presses
  Check; the client that answers hands over the step's canned inventory (what the picker lists).

Copying from the picker needs the other computer's package, which no canned client builds: a
pull started from it fails, and a guide shows the picker, not the copy.
"""

from __future__ import annotations

import json
from typing import Any

#: This computer's LAN address, the other computer's, and this one's mesh address (the CGNAT
#: range Tailscale uses). Folded into IDs only: no picture shows an address.
_LAN = "192.168.1.20"
_PEER = "192.168.1.30"
_MESH = "100.101.102.103"
#: This computer's access code, and the other computer's (nine digits each).
_KEY = "482915736"
_PEER_KEY = "135792468"
#: Where the Tailscale app is found when it is "installed".
_APP = "/Applications/Tailscale.app"
#: What the other computer has when a step names no inventory.
DEFAULT_INVENTORY: dict[str, Any] = {
    "machine": "Laptop",
    "decks": [
        {"id": 1, "name": "English", "cards": 0, "note_types": []},
        {
            "id": 2,
            "name": "English::Phrasal Verbs",
            "cards": 120,
            "note_types": ["Phrasal Verbs"],
        },
        {
            "id": 3,
            "name": "English::Speaking",
            "cards": 40,
            "note_types": ["Speaking"],
        },
        {"id": 4, "name": "Python", "cards": 0, "note_types": []},
        {"id": 5, "name": "Python::01 Lists", "cards": 24, "note_types": ["Quiz"]},
    ],
    "note_types": [
        {"name": "Phrasal Verbs", "fields": ["Meaning", "Phrasal"], "notes": 60},
        {"name": "Speaking", "fields": ["Front", "Back"], "notes": 40},
        {"name": "Quiz", "fields": ["Prompt", "Answer"], "notes": 24},
    ],
    "config": {
        "features": ["auto_flip", "voice_answer", "smart_notes"],
        "rule_note_types": ["Phrasal Verbs"],
        "tools": [],
    },
}


class CannedSync:
    """Puts the canned world of the Sync pane in place for the run, and its state per shot."""

    def __init__(self, manager: Any) -> None:
        self._manager = manager
        self._tailscale = "not_installed"
        self._sharing = _CannedSharing()
        self._inventory: dict[str, Any] = DEFAULT_INVENTORY

    def install(self) -> None:
        """Bind the canned addresses, detector, socket and client, and mint the fixed code."""
        from omnia.core.sync.identity import machine
        from omnia.gui.shell.sync import page
        from omnia.gui.shell.sync.tailscale import helper

        machine.local_addresses = self.addresses  # type: ignore[assignment]
        helper.TailscaleDetector = lambda: _CannedDetector(self)  # type: ignore[misc]
        page.session = self._sharing  # type: ignore[assignment]
        page.SyncClient = lambda address: _CannedClient(self)  # type: ignore[misc]
        # The identity's key, which the access code is read from (``machine.toml [sync]``).
        self._manager.config.update_section(machine.SECTION, {"key": _KEY})

    def apply(self, tailscale: str, sharing: bool) -> None:
        """This shot's Tailscale state, and whether sharing is on as the pane opens."""
        from omnia.core.sync import MachineSettings

        self._tailscale = tailscale
        self._sharing.on = sharing
        MachineSettings(self._manager.config).set_sharing(sharing)

    def offer(self, inventory: dict[str, Any] | None) -> None:
        """What the other computer has, for the next Check."""
        self._inventory = inventory or DEFAULT_INVENTORY

    def withdraw(self) -> None:
        """Sharing off, no remembered peer, the default inventory: the next shot starts clean."""
        from omnia.core.sync import MachineSettings
        from omnia.gui.shell.sync.page import PEER_CODE_KEY, PEER_KEY

        self._sharing.on = False
        self._inventory = DEFAULT_INVENTORY
        repo = self._manager.config
        MachineSettings(repo).set_sharing(False)
        repo.update_section("sync", {PEER_KEY: "", PEER_CODE_KEY: ""})

    def addresses(self) -> list[str]:
        """This computer's addresses, best first, as the shot's Tailscale state has them."""
        return [_MESH, _LAN] if self._tailscale == "connected" else [_LAN]

    @property
    def tailscale(self) -> str:
        """The shot's Tailscale state."""
        return self._tailscale

    @property
    def inventory(self) -> dict[str, Any]:
        """What the other computer has."""
        return self._inventory

    @staticmethod
    def peer() -> tuple[str, str]:
        """The other computer's ID and access code, as its pane would show them."""
        from omnia.core.sync import DEFAULT_PORT, format_machine_id, format_passcode

        return format_machine_id(_PEER, DEFAULT_PORT), format_passcode(_PEER_KEY)


class _CannedSharing:
    """The sharing socket's module surface (``running``/``start``/``stop``), opening nothing."""

    def __init__(self) -> None:
        self.on = False

    def running(self) -> bool:
        """Whether sharing is "on"."""
        return self.on

    def start(self, *_args: Any, **_kwargs: Any) -> bool:
        """Turn sharing "on"; it always starts."""
        self.on = True
        return True

    def stop(self) -> None:
        """Turn sharing "off"."""
        self.on = False


class _CannedDetector:
    """Tailscale's detector, answering the shot's state."""

    def __init__(self, sync: CannedSync) -> None:
        self._sync = sync

    def detect(self) -> Any:
        """The shot's Tailscale state, with the canned addresses."""
        from omnia.core.sync.tailscale import MACOS, NOT_INSTALLED, TailscaleStatus

        state = self._sync.tailscale
        connected = state == "connected"
        installed = state != NOT_INSTALLED
        return TailscaleStatus(
            state=state,
            platform=MACOS,
            app=_APP if installed else "",
            installed=installed,
            mesh_address=_MESH if connected else "",
            addresses=tuple(self._sync.addresses()),
        )


class _CannedClient:
    """The other computer's answers: it says hello and hands over the canned inventory."""

    def __init__(self, sync: CannedSync) -> None:
        self._sync = sync

    def hello(self) -> None:
        """The code is right and the versions match."""

    def inventory(self) -> Any:
        """What the other computer has (read through the real inventory parser)."""
        from omnia.core.sync import PROTOCOL, Inventory

        data = {"protocol": PROTOCOL, **self._sync.inventory}
        return Inventory.from_json(json.dumps(data))
