"""Pulling a chosen part of one machine's Omnia setup onto another (ADR-020).

The transport is deliberately dumb — HTTP and JSON, read-only, one session at a time — so that
everything interesting stays here as pure logic: what a source machine offers, what of it
applies to the target, and what has to be skipped and why.

This package holds the parts that need no Anki:

* :mod:`.identity` — which machine this is, how another one reaches it, and the code that
  opens it;
* :mod:`.protocol` — the wire: what a source offers, what one machine asks another to pack, the
  source's read-only session (ADR-020's five conditions, in code) and the target's client;
* :mod:`.pull` — what the target asks for, what it would land on, and how far the pull has got;
* :mod:`.tailscale` — whether this computer can be reached from another network, and the
  official installer that makes it so.

Nothing here imports ``aqt`` or ``anki``: the service takes a callable that reads the collection,
and marshalling that onto the Qt main thread is the caller's job.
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
from omnia.core.sync.protocol.client import (
    PACK_TIMEOUT_SECONDS,
    TIMEOUT_SECONDS,
    SyncClient,
    SyncError,
)
from omnia.core.sync.protocol.inventory import (
    PROTOCOL,
    ConfigSummary,
    DeckEntry,
    Inventory,
    InventoryError,
    NoteTypeEntry,
)
from omnia.core.sync.protocol.package import (
    PackageError,
    PackageOffer,
    PackageRequest,
)
from omnia.core.sync.protocol.service import (
    HELLO_PATH,
    INVENTORY_PATH,
    LOCKOUT_SECONDS,
    MAX_ATTEMPTS,
    PACKAGE_PATH,
    TOKEN_HEADER,
    Session,
)
from omnia.core.sync.pull.clash import (
    KEEP,
    OVERRIDE,
    Clashes,
    NoteTypeClash,
    find_clashes,
)
from omnia.core.sync.pull.progress import (
    DONE,
    DOWNLOADING,
    FAILED,
    IMPORTING,
    PREPARING,
    Progress,
    ProgressTracker,
    format_bytes,
    format_duration,
)
from omnia.core.sync.pull.selection import (
    DROPPED,
    IDLE,
    NEEDED,
    OfferSelection,
)
from omnia.core.sync.pull.tree import (
    PARTIAL,
    PICKED,
    UNPICKED,
    DeckNode,
    DeckRow,
    DeckSelection,
    DeckTree,
)

__all__ = [
    "DEFAULT_PORT",
    "DONE",
    "DOWNLOADING",
    "DROPPED",
    "FAILED",
    "GROUP",
    "HELLO_PATH",
    "IDLE",
    "ID_DIGITS",
    "IMPORTING",
    "INVENTORY_PATH",
    "KEEP",
    "KIND_LAN",
    "KIND_MESH",
    "KIND_OTHER",
    "KIND_ULA",
    "KIND_VIRTUAL",
    "LOCKOUT_SECONDS",
    "MAX_ATTEMPTS",
    "NEEDED",
    "OVERRIDE",
    "PACKAGE_PATH",
    "PACK_TIMEOUT_SECONDS",
    "PARTIAL",
    "PASSCODE_DIGITS",
    "PICKED",
    "PREPARING",
    "PROTOCOL",
    "TIMEOUT_SECONDS",
    "TOKEN_HEADER",
    "UNPICKED",
    "Address",
    "Clashes",
    "ConfigSummary",
    "DeckEntry",
    "DeckNode",
    "DeckRow",
    "DeckSelection",
    "DeckTree",
    "Inventory",
    "InventoryError",
    "MachineIdentity",
    "MachineSettings",
    "NoteTypeClash",
    "NoteTypeEntry",
    "OfferSelection",
    "PackageError",
    "PackageOffer",
    "PackageRequest",
    "PairingAddress",
    "PairingError",
    "Progress",
    "ProgressTracker",
    "Session",
    "SyncClient",
    "SyncError",
    "access_code",
    "find_clashes",
    "format_bytes",
    "format_duration",
    "format_machine_id",
    "format_passcode",
    "local_addresses",
    "machine_id",
    "new_token",
    "parse_machine_id",
    "parse_passcode",
    "rank_addresses",
]
