"""Where this machine's Anki keeps its profiles and add-ons (:class:`AnkiFolders`)."""

from __future__ import annotations

import os
import sys
from pathlib import Path


class AnkiFolders:
    """The Anki base folder and its ``addons21``, per platform (``ANKI_BASE`` wins)."""

    @staticmethod
    def base() -> Path:
        """Return the Anki base folder this machine's Anki actually uses.

        ``ANKI_BASE`` wins, because Anki itself honours it: pointing Anki at another base folder and
        then installing the add-on into the default one leaves you debugging an add-on that is not
        loaded. It is the normal way to run a throwaway profile — a second Anki with its own
        collection, for testing something that writes to notes — so the install script has to agree
        with the app rather than assume the default.
        """
        override = os.environ.get("ANKI_BASE")
        if override:
            return Path(override)
        if sys.platform == "darwin":
            return Path.home() / "Library" / "Application Support" / "Anki2"
        # Branch on sys.platform rather than os.name: it says the same thing here, and it is the one
        # a test can substitute — pathlib picks PosixPath/WindowsPath off os.name, so patching THAT
        # makes every Path in the process try to be a WindowsPath on a Mac.
        if sys.platform.startswith("win"):
            appdata = os.environ.get("APPDATA")
            return Path(appdata) / "Anki2" if appdata else Path.home() / "Anki2"
        return Path.home() / ".local" / "share" / "Anki2"

    @staticmethod
    def addons() -> Path:
        """Return the platform-specific Anki ``addons21`` directory."""
        return AnkiFolders.base() / "addons21"
