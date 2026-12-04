"""Whether this computer has Tailscale, and whether it is connected through it.

Sync goes straight from one computer to the other, so two computers on different networks can
only reach each other through a mesh network both are signed in to. :mod:`..identity.reachability`
already prefers such an address when it builds the ID; this answers the question the Sync pane
asks before that: is there one, and if not, which step is missing?

Three states, each with its own next step:

* **not installed** — nothing on disk where the official installer puts it;
* **installed, not connected** — the app is there, but this computer has no mesh address (it
  is not signed in, or it is switched off);
* **connected** — this computer has a mesh address. That is decided from the ADDRESSES alone,
  not from the files, so a Tailscale installed somewhere this module does not look still reads
  as connected once it is.

The two directions of being wrong are not equal. Ranking a mesh-range address first is a silent
preference inside the ID, harmless when wrong. Telling the user "connected through Tailscale" is a
CLAIM: the mesh range is shared address space that Tailscale uses but does not own, and a phone
tether, a built-in mobile modem or a campus network can hand a computer an address from it with
no Tailscale anywhere. So the status also carries whether Tailscale was found on disk, and only
the two together (:attr:`TailscaleStatus.through_tailscale`) are said out loud.

Install detection looks at files, never at a process: no ``tailscale status`` subprocess, no
registry. A path check answers in microseconds on every platform and cannot hang on a daemon that
is not answering, which matters because the pane asks every time it opens. The paths are the ones
the official installers use:

* macOS: ``/Applications/Tailscale.app`` (the standalone package and the App Store build both
  land there);
* Windows: ``%ProgramFiles%\\Tailscale\\`` — ``tailscale-ipn.exe`` is the tray app a user signs
  in from, ``tailscale.exe`` the command line;
* Linux: ``tailscale`` on ``PATH``. There is no app to open on Linux: signing in happens in a
  terminal.

Pure: no ``aqt``. Every touch of the machine (the platform, the environment, the file checks, the
``PATH`` lookup and the address probe) is injected, so each platform's answer unit-tests on any
platform.
"""

from __future__ import annotations

import os
import shutil
import sys
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from pathlib import PureWindowsPath
from typing import Optional

from omnia.core.sync.identity.pairing import PairingError, parse_machine_id
from omnia.core.sync.identity.reachability import (
    KIND_MESH,
    local_addresses,
    rank_addresses,
)

NOT_INSTALLED = "not_installed"
NOT_CONNECTED = "not_connected"
CONNECTED = "connected"

MACOS = "darwin"
WINDOWS = "win32"
LINUX = "linux"

_MAC_APP = "/Applications/Tailscale.app"
_WINDOWS_DEFAULT_PROGRAM_FILES = "C:\\Program Files"


def platform_family(platform: str) -> str:
    """Fold ``sys.platform`` onto the three platforms this module knows (``linux2`` → linux)."""
    if platform.startswith("win"):
        return WINDOWS
    if platform == MACOS:
        return MACOS
    return LINUX


@dataclass(frozen=True)
class TailscaleStatus:
    """What the Sync pane needs to know about Tailscale on this computer.

    Attributes:
        state: :data:`NOT_INSTALLED`, :data:`NOT_CONNECTED` or :data:`CONNECTED`.
        platform: :data:`MACOS`, :data:`WINDOWS` or :data:`LINUX` — which next step makes sense
            depends on it (Linux has no installer to download and no app to open).
        app: The app to open so the user can sign in, or "" when there is none to open (Linux,
            or not installed).
        installed: Whether Tailscale was found where its installers put it. Independent of
            ``state`` on purpose: a CONNECTED state with nothing installed is a mesh-range address
            from something else, or a Tailscale kept somewhere unusual.
        mesh_address: This computer's mesh address when connected, else "".
        addresses: Every address the probe found, best first. Handed on so the ID can be rebuilt
            from the SAME answer rather than probing the network a second time on the Qt thread.
    """

    state: str
    platform: str
    app: str = ""
    installed: bool = False
    mesh_address: str = ""
    addresses: tuple[str, ...] = field(default=())

    @property
    def connected(self) -> bool:
        """Whether this computer has a mesh address right now."""
        return self.state == CONNECTED

    @property
    def through_tailscale(self) -> bool:
        """Whether it is safe to SAY this computer is connected through Tailscale.

        A mesh address alone is not proof: see the module docstring. Tailscale found on disk as
        well is.
        """
        return self.connected and self.installed

    @staticmethod
    def id_on_mesh(machine_id: str) -> bool:
        """Whether ``machine_id`` was built on a mesh address — whether it works from anywhere.

        An ID minted before Tailscale connected carries the LAN address and keeps carrying it
        until it is built again: it then works on the same network only. A malformed or empty ID
        is not on the mesh.
        """
        try:
            host, _port = parse_machine_id(machine_id)
        except PairingError:
            return False
        ranked = rank_addresses([host])
        return bool(ranked) and ranked[0].kind == KIND_MESH


class TailscaleDetector:
    """Reads Tailscale's state on this computer from files and addresses, never a process.

    Args:
        platform: ``sys.platform`` (any ``win*``/``darwin``/other).
        environ: The environment, for ``%ProgramFiles%`` on Windows.
        exists: Whether a path exists (a test answers from a set).
        which: ``shutil.which``, for Linux's ``PATH`` lookup.
        addresses: The address probe; :func:`~..identity.reachability.local_addresses`.
    """

    def __init__(
        self,
        platform: str = sys.platform,
        *,
        environ: Optional[Mapping[str, str]] = None,
        exists: Callable[[str], bool] = os.path.exists,
        which: Callable[[str], Optional[str]] = shutil.which,
        addresses: Callable[[], list[str]] = local_addresses,
    ) -> None:
        self._platform = platform_family(platform)
        self._environ = os.environ if environ is None else environ
        self._exists = exists
        self._which = which
        self._addresses = addresses

    def detect(self) -> TailscaleStatus:
        """This computer's state, probing the addresses once.

        Connected wins over the file checks: a mesh address is proof, and a missing file only
        means it was installed somewhere this module does not look.
        """
        found = self._addresses()
        mesh = next(
            (
                address.ip
                for address in rank_addresses(found)
                if address.kind == KIND_MESH
            ),
            "",
        )
        app = self._app()
        installed = bool(app) or self._installed_without_app()
        if mesh:
            state = CONNECTED
        elif installed:
            state = NOT_CONNECTED
        else:
            state = NOT_INSTALLED
        return TailscaleStatus(
            state=state,
            platform=self._platform,
            app=app,
            installed=installed,
            mesh_address=mesh,
            addresses=tuple(found),
        )

    def _app(self) -> str:
        """The app a user signs in from, or "" when there is none on disk."""
        if self._platform == MACOS:
            return _MAC_APP if self._exists(_MAC_APP) else ""
        if self._platform == WINDOWS:
            tray = str(self._program_dir() / "tailscale-ipn.exe")
            return tray if self._exists(tray) else ""
        return ""  # Linux: signing in happens in a terminal, there is nothing to open

    def _installed_without_app(self) -> bool:
        """Installed, with nothing a user could open: Linux's command line, Windows' alone."""
        if self._platform == WINDOWS:
            return self._exists(str(self._program_dir() / "tailscale.exe"))
        if self._platform == LINUX:
            return self._which("tailscale") is not None
        return False

    def _program_dir(self) -> PureWindowsPath:
        # PureWindowsPath, not Path: the Windows answer has to be built the same on the macOS
        # and Linux machines the tests run on.
        root = self._environ.get("ProgramFiles") or _WINDOWS_DEFAULT_PROGRAM_FILES
        return PureWindowsPath(root) / "Tailscale"
