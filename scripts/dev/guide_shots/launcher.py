"""Starts a throwaway Anki on a scratch base folder (:class:`AnkiLauncher`).

Run BY ANKI'S OWN INTERPRETER, as a script, by :class:`~.isolated_anki.IsolatedAnki`::

    <anki python> launcher.py <scratch base folder> <profile name>

Four things stand between ``aqt`` and an unattended run beside the maintainer's own Anki:

* **Anki's single-instance lock is keyed on the user name alone**, not on the base folder, so a
  second Anki with ``-b`` only prints "Already running; reusing existing instance." and exits.
  The lock's key (``AnkiApp.KEY``) is replaced with one of this process's own first.
* **A new base folder opens on dialogs**: the language picker, the profile picker, the update
  check. The preferences are written before Anki reads them: a profile, a language, no first
  run, no update or add-on update check, no sync.

* **Every Anki shares one temp folder and deletes it whole as it exits** (``anki.utils.tmpdir``):
  this one closing would take the files the maintainer's Anki is using. It gets its own, in the
  scratch folder.
* **Omnia serves on fixed ports** (word lookup on 8766, sharing on 8767), which are the
  maintainer's own Anki's: started after this one, it could not have them. Whatever asks for a
  fixed port here is given a free one, and goes on saying the one it asked for.

Imports nothing from the repo (only ``aqt``/``anki``), and refuses a base folder the harness
did not make (no :data:`MARKER` in it), as a last guard against pointing it at real data.
"""

from __future__ import annotations

import os
import socket
import sys
import time
from pathlib import Path
from typing import Any

#: The file :class:`~.isolated_anki.IsolatedAnki` leaves in every base folder it makes.
MARKER = ".omnia-guide-shots"


class AnkiLauncher:
    """Seeds a scratch base folder's preferences, then runs Anki on it."""

    def __init__(self, base: Path, profile: str) -> None:
        self._base = base
        self._profile = profile

    def seed(self) -> None:
        """Write the preferences a fresh base folder would otherwise ask for in dialogs.

        Raises:
            SystemExit: The folder was not made by the harness.
        """
        if not (self._base / MARKER).is_file():
            raise SystemExit(f"refusing {self._base}: not a guide-shots scratch base")
        from anki.utils import int_version
        from aqt.profiles import ProfileManager

        manager = ProfileManager(
            ProfileManager.get_created_base_folder(str(self._base))
        )
        manager.setupMeta()
        manager.meta.update(
            firstRun=False,
            defaultLang="en_US",
            check_for_updates=False,
            last_addon_update_check=int(time.time()),
            last_run_version=int_version(),
        )
        manager.create(self._profile)
        manager.name = self._profile
        data = manager.db.scalar(
            "select cast(data as blob) from profiles where name = ?", self._profile
        )
        manager.profile = manager._unpickle(data)
        manager.profile.update(autoSync=False, syncMedia=False, syncKey=None)
        manager.save()
        manager.db.close()

    def own_temp_folder(self) -> Path:
        """Point Anki at a temp folder of this run's own, which it does not clean up itself.

        ``tmpdir`` registers that cleanup only while it has no folder yet, and the harness
        deletes the scratch folder.
        """
        from anki import utils

        folder = self._base.parent / "anki_temp"
        utils._tmpdir = str(folder)
        return folder

    @staticmethod
    def leave_fixed_ports() -> None:
        """Have every socket of this process that asks for a port of its own get a free one."""
        real = socket.socket.bind

        def bind(sock: socket.socket, address: Any) -> None:
            if isinstance(address, tuple) and len(address) > 1 and address[1]:
                address = (address[0], 0, *address[2:])
            real(sock, address)

        socket.socket.bind = bind  # type: ignore[method-assign,assignment]

    def run(self) -> None:
        """Run Anki on the scratch base and profile until it quits.

        The locale is pinned to US English first: the webviews format numbers by it (``1,2 s``
        under a Vietnamese system locale), and a picture must not depend on whose Mac took it.
        """
        self.own_temp_folder()
        self.leave_fixed_ports()
        import aqt
        from aqt.qt import QLocale

        QLocale.setDefault(
            QLocale(QLocale.Language.English, QLocale.Country.UnitedStates)
        )
        aqt.AnkiApp.KEY = f"omnia-guide-shots-{os.getpid()}"
        aqt._run(["anki", "-b", str(self._base), "-p", self._profile])


def main(argv: list[str]) -> int:
    """``launcher.py <base> <profile>``: seed, then run."""
    # Run as a script, this folder is sys.path[0]; its modules are not meant to be top-level.
    if sys.path and Path(sys.path[0]).resolve() == Path(__file__).resolve().parent:
        sys.path.pop(0)
    base, profile = Path(argv[1]), argv[2]
    launcher = AnkiLauncher(base, profile)
    launcher.seed()
    launcher.run()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
