"""Starts a throwaway Anki on a scratch base folder (:class:`AnkiLauncher`).

Run BY ANKI'S OWN INTERPRETER, as a script, by :class:`~.isolated_anki.IsolatedAnki`::

    <anki python> launcher.py <scratch base folder> <profile name>

Two things stand between ``aqt`` and an unattended run beside the maintainer's own Anki:

* **Anki's single-instance lock is keyed on the user name alone**, not on the base folder, so a
  second Anki with ``-b`` only prints "Already running; reusing existing instance." and exits.
  The lock's key (``AnkiApp.KEY``) is replaced with one of this process's own first.
* **A new base folder opens on dialogs**: the language picker, the profile picker, the update
  check. The preferences are written before Anki reads them: a profile, a language, no first
  run, no update or add-on update check, no sync.

Imports nothing from the repo (only ``aqt``/``anki``), and refuses a base folder the harness
did not make (no :data:`MARKER` in it), as a last guard against pointing it at real data.
"""

from __future__ import annotations

import os
import sys
import time
from pathlib import Path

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

    def run(self) -> None:
        """Run Anki on the scratch base and profile until it quits.

        The locale is pinned to US English first: the webviews format numbers by it (``1,2 s``
        under a Vietnamese system locale), and a picture must not depend on whose Mac took it.
        """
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
