"""The wire between two machines: what a source offers, and how it is served and fetched.

* :mod:`.inventory` — what a source offers, as data;
* :mod:`.package` — what one machine asks another to pack, and what that request may mean;
* :mod:`.service` — the source's read-only session (ADR-020's five conditions, in code);
* :mod:`.client` — the target's side, whose whole job is that every failure names its own fix.
"""

from __future__ import annotations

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

__all__ = [
    "HELLO_PATH",
    "INVENTORY_PATH",
    "LOCKOUT_SECONDS",
    "MAX_ATTEMPTS",
    "PACKAGE_PATH",
    "PACK_TIMEOUT_SECONDS",
    "PROTOCOL",
    "TIMEOUT_SECONDS",
    "TOKEN_HEADER",
    "ConfigSummary",
    "DeckEntry",
    "Inventory",
    "InventoryError",
    "NoteTypeEntry",
    "PackageError",
    "PackageOffer",
    "PackageRequest",
    "Session",
    "SyncClient",
    "SyncError",
]
