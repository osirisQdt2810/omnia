"""Which machine this is, how another one reaches it, and the code that opens it.

* :mod:`.pairing` — the number one machine shows and the code that opens it;
* :mod:`.reachability` — which of this machine's addresses another one could actually dial;
* :mod:`.machine` — this machine's key, port and sharing switch, kept OFF the collection.
"""

from __future__ import annotations

from omnia.core.sync.identity.machine import (
    MachineIdentity,
    MachineSettings,
    access_code,
    machine_id,
)
from omnia.core.sync.identity.pairing import (
    DEFAULT_PORT,
    GROUP,
    ID_DIGITS,
    PASSCODE_DIGITS,
    PairingAddress,
    PairingError,
    format_machine_id,
    format_passcode,
    new_token,
    parse_machine_id,
    parse_passcode,
)
from omnia.core.sync.identity.reachability import (
    KIND_LAN,
    KIND_MESH,
    KIND_OTHER,
    KIND_ULA,
    KIND_VIRTUAL,
    Address,
    local_addresses,
    rank_addresses,
)

__all__ = [
    "DEFAULT_PORT",
    "GROUP",
    "ID_DIGITS",
    "KIND_LAN",
    "KIND_MESH",
    "KIND_OTHER",
    "KIND_ULA",
    "KIND_VIRTUAL",
    "PASSCODE_DIGITS",
    "Address",
    "MachineIdentity",
    "MachineSettings",
    "PairingAddress",
    "PairingError",
    "access_code",
    "format_machine_id",
    "format_passcode",
    "local_addresses",
    "machine_id",
    "new_token",
    "parse_machine_id",
    "parse_passcode",
    "rank_addresses",
]
