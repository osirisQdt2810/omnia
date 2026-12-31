"""The file a feature's remembered answers are kept in (:class:`AnswerFile`).

A plain JSON file under ``user_files/``, NOT the collection config, for three reasons that all
point the same way. A clipper's request runs on the HTTP worker thread, and ``col.db`` is not
safe to write from one. The config write is read-blob → mutate → write-blob, so an answer
arriving while the settings dialog is being saved would put the old table back over the user's
settings. And the feature config domain is the SYNCED one, so five hundred cached answers would
ride to AnkiWeb and every other device. A cache is per-machine scratch; ``user_files/`` is where
that goes, and Anki preserves it across add-on updates.

Pure: stdlib only.
"""

from __future__ import annotations

import contextlib
import json
import os
import tempfile
from pathlib import Path
from typing import Any

from omnia.core.components.logs import get_logger

logger = get_logger("answers")


class AnswerFile:
    """One JSON file holding a map, read and written whole.

    Every failure is swallowed to an empty store. A cache that cannot be read is a cache miss,
    which costs one LLM call; a cache that raises would fail the answer itself, which is the
    thing the user actually asked for.
    """

    def __init__(self, path: Path) -> None:
        self._path = path

    def read(self) -> dict[str, Any]:
        """The stored map; empty when the file is missing, unreadable or half-written."""
        try:
            loaded = json.loads(self._path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {}
        return loaded if isinstance(loaded, dict) else {}

    def write(self, store: dict[str, Any]) -> None:
        """Replace the file with ``store``; a write that cannot happen is only logged."""
        path = self._path
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            # Written beside the target and renamed over it: a crash (or a second Anki)
            # mid-write would otherwise leave a truncated file, and the next read would
            # throw the whole cache away rather than lose one entry.
            handle, temporary = tempfile.mkstemp(
                dir=str(path.parent), prefix=path.name, suffix=".tmp"
            )
            try:
                with os.fdopen(handle, "w", encoding="utf-8") as stream:
                    json.dump(store, stream, separators=(",", ":"))
                os.replace(temporary, path)
            except BaseException:
                with contextlib.suppress(OSError):
                    os.unlink(temporary)
                raise
        except OSError:
            logger.debug("answers: could not write %s", path.name, exc_info=True)
