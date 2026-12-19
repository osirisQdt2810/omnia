"""Does a microphone send sound? A quick check of its levels (pure).

Some microphones open without an error and send only exact digital silence: a Bluetooth headset
whose microphone another device holds (multipoint, a phone call), or one stuck in a profile
switch. A real room always carries some noise, so zeros are never a quiet room (ADR-099).
:class:`InputCheck` reads a few seconds of levels and says which it is: no sound at all, sound
but very quiet, or sound (ADR-117). The settings' level check under the Microphone picker shows
it while it listens.

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

from omnia.core.intelligence.speech.listening.features import SILENCE_DB

#: How much audio is heard before a verdict.
CHECK_MS = 1500
#: A loudest frame below this, with some sound, is a microphone turned nearly all the way down.
QUIET_DB = -65.0

WAITING = "waiting"
SILENT = "silent"
QUIET = "quiet"
SOUND = "sound"


class InputCheck:
    """Reads a microphone's levels and says whether it sends sound."""

    def __init__(self) -> None:
        self.heard_ms = 0
        self.level_db = SILENCE_DB
        self.peak_db = SILENCE_DB

    def feed(self, level_db: float, frame_ms: int) -> None:
        """Take one frame's level."""
        self.heard_ms += frame_ms
        self.level_db = level_db
        self.peak_db = max(self.peak_db, level_db)

    @property
    def verdict(self) -> str:
        """:data:`WAITING` until :data:`CHECK_MS` are heard; then :data:`SILENT` (digital
        silence only), :data:`QUIET` (its loudest below :data:`QUIET_DB`) or :data:`SOUND`.
        """
        if self.peak_db > SILENCE_DB and self.peak_db >= QUIET_DB:
            return SOUND
        if self.heard_ms < CHECK_MS:
            return WAITING
        return SILENT if self.peak_db <= SILENCE_DB else QUIET
