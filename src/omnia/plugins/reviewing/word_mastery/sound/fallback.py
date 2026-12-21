"""What plays when no clip of the Sound field is an item's (:class:`SoundFallback`).

Pure: no ``aqt``/``anki`` imports. A target says what a round does then (``no_clip``): speak the
item with a TTS voice (``tts``, the default) or play nothing (``none``). A spoken item is kept
in the media folder under a name made from its text and language, so it is synthesised once and
played from the file after that; the name starts with ``_``, which Anki's Check Media never
counts as unused.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass

SPEAK = "tts"
SILENT = "none"
NO_CLIP_CHOICES = (SPEAK, SILENT)
#: The start of every spoken item's file name.
CLIP_PREFIX = "_omnia_ms_"


@dataclass(frozen=True)
class SoundFallback:
    """What a target plays for an item with no clip of its own.

    Attributes:
        mode: :data:`SPEAK` or :data:`SILENT`.
    """

    mode: str = SPEAK

    @classmethod
    def of(cls, stored: object) -> SoundFallback:
        """Read a stored ``no_clip`` leniently (anything else speaks)."""
        return cls(SILENT if stored == SILENT else SPEAK)

    @property
    def speaks(self) -> bool:
        """An item with no clip is spoken."""
        return self.mode == SPEAK

    @staticmethod
    def stem(text: str, language: str) -> str:
        """The media file name (without its extension) of ``text`` spoken in ``language``."""
        digest = hashlib.sha1(f"{language}\x1f{text}".encode()).hexdigest()[:20]
        return f"{CLIP_PREFIX}{digest}"
