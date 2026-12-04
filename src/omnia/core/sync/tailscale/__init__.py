"""Getting two computers on different networks connected through Tailscale.

Sync dials the other computer directly, so on two different networks it needs a mesh network
both computers are signed in to. This package is what the Sync pane's Tailscale row stands on:

* :mod:`.detector` — whether Tailscale is installed here and whether this computer is connected
  through it, from files and addresses alone;
* :mod:`.installer` — the official installer for this platform, resolved from Tailscale's stable
  channel and downloaded verified against the size and SHA-256 it publishes.

Nothing here imports ``aqt``, and nothing here runs a process: opening the installer or the app is
the pane's job, and the OS asks the user to approve both.
"""

from __future__ import annotations

from omnia.core.sync.tailscale.detector import (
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
from omnia.core.sync.tailscale.installer import (
    INDEX_URL,
    LINUX_INSTALL_PAGE,
    STABLE_CHANNEL,
    InstallerError,
    TailscaleInstaller,
    head_content_length,
)

__all__ = [
    "CONNECTED",
    "INDEX_URL",
    "LINUX",
    "LINUX_INSTALL_PAGE",
    "MACOS",
    "NOT_CONNECTED",
    "NOT_INSTALLED",
    "STABLE_CHANNEL",
    "WINDOWS",
    "InstallerError",
    "TailscaleDetector",
    "TailscaleInstaller",
    "TailscaleStatus",
    "head_content_length",
    "platform_family",
]
