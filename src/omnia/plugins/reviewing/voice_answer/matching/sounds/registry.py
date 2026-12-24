"""The sound algorithms Word match can be set to, by id (pure).

An id this build does not know (a newer build's, synced) reads as :data:`DEFAULT_SOUND`.

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

from omnia.core.language.i18n import Text
from omnia.plugins.reviewing.voice_answer.matching.sounds.likeness import SoundLikeness

#: What Word match compares sounds by unless set otherwise.
DEFAULT_SOUND = "ipa"
#: What scores a pair the chosen algorithm cannot (it needs no dictionary).
FALLBACK_SOUND = "metaphone"


class SoundRegistry:
    """Id -> sound algorithm, in the order the settings offer them."""

    def __init__(self) -> None:
        self._algorithms: dict[str, SoundLikeness] = {}

    def register(self, cls: type[SoundLikeness]) -> type[SoundLikeness]:
        """Class decorator: record ``cls`` under its ``id``."""
        if cls.id in self._algorithms:
            raise ValueError(f"sound algorithm {cls.id!r} is already registered")
        self._algorithms[cls.id] = cls()
        return cls

    def ids(self) -> tuple[str, ...]:
        return tuple(self._algorithms)

    def labels(self) -> dict[str, Text]:
        """``{id: label}``, for the settings' tabs."""
        return {sid: algorithm.label for sid, algorithm in self._algorithms.items()}

    def help(self) -> dict[str, Text]:
        """``{id: one line of help}``, shown under the picked tab."""
        return {sid: algorithm.help for sid, algorithm in self._algorithms.items()}

    def chain(self, sound_id: str) -> tuple[SoundLikeness, ...]:
        """The algorithm stored as ``sound_id``, then the one asked when it cannot say."""
        chosen = sound_id if sound_id in self._algorithms else DEFAULT_SOUND
        return tuple(
            self._algorithms[sid] for sid in dict.fromkeys((chosen, FALLBACK_SOUND))
        )


SOUNDS = SoundRegistry()
register_sound = SOUNDS.register
