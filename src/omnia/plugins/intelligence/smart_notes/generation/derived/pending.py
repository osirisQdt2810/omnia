"""The derived refreshes asked for and not yet finished, kept between restarts (:class:`PendingRefreshes`).

A refresh reads every note first and writes once at the end, so one cut short (Anki closed
mid-pass, the collection gone) wrote nothing at all, and the sample update that asked for it
would never be applied to the notes already there. Each refresh is noted here when it starts and
crossed off when it has written (or the learner stopped it); whatever is still here at the next
profile load is run again from the start, in the background.

A file in the add-on's ``user_files`` folder, never the collection (one machine's unfinished
work is not another's), keyed by profile because note types belong to one profile's collection.

Pure: no ``aqt``/``anki`` import; the folder is injected, so tests use ``tmp_path``.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

from omnia.core.components.logs import get_logger

logger = get_logger("smart_notes")

FILE_NAME = "derived-refresh.json"


class PendingRefreshes:
    """Which note types' derived refreshes are still to finish, per profile.

    Args:
        directory: The folder the file lives in (created on first write).
    """

    def __init__(self, directory: Path) -> None:
        self._path = Path(directory) / FILE_NAME

    def of(self, profile: str) -> list[str]:
        """The note types of ``profile`` whose refresh has not finished, in the order asked."""
        return list(self._load().get(profile, []))

    def add(self, profile: str, note_type: str) -> None:
        """Note that ``note_type``'s refresh started (kept until :meth:`remove`)."""
        data = self._load()
        names = data.setdefault(profile, [])
        if note_type not in names:
            names.append(note_type)
            self._save(data)

    def remove(self, profile: str, note_type: str) -> None:
        """Cross ``note_type``'s refresh off (it wrote, or there is nothing left to do)."""
        data = self._load()
        names = data.get(profile, [])
        if note_type not in names:
            return
        names.remove(note_type)
        if not names:
            del data[profile]
        self._save(data)

    def _load(self) -> dict[str, list[str]]:
        try:
            raw = json.loads(self._path.read_text(encoding="utf-8"))
        except FileNotFoundError:
            return {}
        except (OSError, ValueError):
            logger.exception(
                "smart_notes: the pending derived refreshes are unreadable"
            )
            return {}
        if not isinstance(raw, dict):
            return {}
        return {
            str(profile): [str(name) for name in names]
            for profile, names in raw.items()
            if isinstance(names, list)
        }

    def _save(self, data: dict[str, list[str]]) -> None:
        if not data:
            self._path.unlink(missing_ok=True)
            return
        self._path.parent.mkdir(parents=True, exist_ok=True)
        partial = self._path.with_suffix(".tmp")
        partial.write_text(json.dumps(data), encoding="utf-8")
        os.replace(partial, self._path)
