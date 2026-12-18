"""One recording kept for replay, in the system's temp folder and nowhere else (pure, stdlib).

A diagnostic view replays what the learner said and runs it through other models, so the take
must outlive the transcription that graded it. It is the learner's voice: it is written to the
temp folder (never the collection's media, never synced) and deleted as soon as its owner moves
on: the next take, the next card, the window closing, the profile closing.
"""

from __future__ import annotations

import contextlib
import os
import tempfile
import uuid
from collections.abc import Hashable
from pathlib import Path
from typing import Optional

from omnia.core.intelligence.providers.stt.provider import audio_mime


class TakeFile:
    """Holds the latest take of one owner (a card, a window) as bytes and as a temp file.

    Args:
        prefix: The file-name prefix this holder writes, distinct per holder: a holder sweeps
            files of its own prefix left behind by a crash, and must never touch another's.
        directory: Where the file goes; the system temp folder by default.
    """

    def __init__(self, prefix: str, directory: Optional[Path] = None) -> None:
        self._prefix = prefix
        self._directory = directory
        self._path: Optional[Path] = None
        self._audio = b""
        self._ext = "wav"
        self._owner: Hashable = None

    @property
    def audio(self) -> bytes:
        """The take's bytes (empty when none is held)."""
        return self._audio

    @property
    def path(self) -> str:
        """The temp file to play (``""`` when none is held)."""
        return str(self._path) if self._path is not None else ""

    @property
    def mime(self) -> str:
        """The take's MIME type, from its extension."""
        return audio_mime(self._ext)

    @property
    def owner(self) -> Hashable:
        """Who the take belongs to (a card id), or None."""
        return self._owner

    def holds(self, owner: Hashable) -> bool:
        """Whether a take is held for ``owner``."""
        return bool(self._audio) and self._owner == owner

    def keep(self, audio: bytes, *, ext: str = "wav", owner: Hashable = None) -> str:
        """Replace the held take with ``audio``; return its temp file's path.

        Raises:
            OSError: When the file cannot be written; the held take is then none.
        """
        self.discard()
        folder = self._directory or Path(tempfile.gettempdir())
        # A crash left files behind: they are this holder's, and it holds one at a time.
        for stale in folder.glob(f"{self._prefix}*"):
            with contextlib.suppress(OSError):
                stale.unlink()
        path = folder / f"{self._prefix}{uuid.uuid4().hex}.{ext.lstrip('.') or 'wav'}"
        # Readable by this user only: the temp folder may be shared, and this is a voice.
        # O_BINARY (Windows only) keeps the C runtime from translating newlines in the audio.
        flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_BINARY", 0)
        with os.fdopen(os.open(path, flags, 0o600), "wb") as handle:
            handle.write(audio)
        self._path, self._audio, self._ext, self._owner = path, audio, ext, owner
        return str(path)

    def discard(self) -> None:
        """Forget the take and delete its file (a file still playing is left for the sweep)."""
        if self._path is not None:
            with contextlib.suppress(OSError):
                self._path.unlink()
        self._path, self._audio, self._owner = None, b"", None
