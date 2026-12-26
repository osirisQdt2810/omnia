"""Trashing the media a written field stopped naming (:class:`ReplacedMedia`).

Anki renames on a collision, so writing a field again leaves its old clip behind, named by
nobody. Every path that writes a generated field ends here, once its write has landed.
"""

from __future__ import annotations

from collections.abc import Iterable
from typing import Any, Optional

from omnia.core.components.logs import get_logger
from omnia.core.system import anki_compat
from omnia.plugins.intelligence.smart_notes.generation.records.provenance import (
    superseded_media,
)

logger = get_logger("smart_notes")


class ReplacedMedia:
    """The media files Omnia wrote that a field named before a write and no longer names."""

    @staticmethod
    def between(before: str, after: str) -> list[str]:
        """Omnia's files that ``before`` names and ``after`` does not, each once."""
        now = set(superseded_media(after))
        return [n for n in dict.fromkeys(superseded_media(before)) if n not in now]

    @staticmethod
    def trash(names: Iterable[str], col: Optional[Any] = None) -> None:
        """Move ``names`` to Anki's media trash, except those a note still names.

        Call it AFTER the write succeeded: a failed write still needs its files. On the main
        thread, or with ``col`` on a thread entitled to it (a ``CollectionOp``). Every note is asked, the written one included, since a copy of the note or
        another of its fields may play the same file. It never raises: a file left behind is
        not worth losing a written note over.
        """
        files = list(dict.fromkeys(names))
        if not files:
            return
        try:
            keep = anki_compat.media_still_referenced(files, col)
            anki_compat.trash_media_files([n for n in files if n not in keep], col)
        except Exception:
            logger.exception(
                "smart_notes: could not trash %d superseded media file(s)", len(files)
            )
