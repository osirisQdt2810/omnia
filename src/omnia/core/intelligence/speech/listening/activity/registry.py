"""The voice activities a listen can use, by the id "Noise handling" stores (pure).

Each implementation registers itself with ``@register_activity``; :meth:`VoiceActivities.create`
builds the one a listen's :class:`~..endpointing.NoiseHandling` names. An id this build does
not know (a newer build's, synced from another computer) or one that cannot run here now
(:meth:`~.contract.VoiceActivity.unavailable`) listens as Standard, never refusing the listen.
"""

from __future__ import annotations

from collections.abc import Iterator, Mapping

from omnia.core.components.logs import get_logger
from omnia.core.intelligence.speech.listening.activity.contract import VoiceActivity
from omnia.core.intelligence.speech.listening.endpointing import STANDARD, Endpointing

logger = get_logger("speech_input")


class VoiceActivities(Mapping[str, type[VoiceActivity]]):
    """Id -> voice activity class, in registration order."""

    def __init__(self) -> None:
        self._classes: dict[str, type[VoiceActivity]] = {}

    def __getitem__(self, activity_id: str) -> type[VoiceActivity]:
        return self._classes[activity_id]

    def __iter__(self) -> Iterator[str]:
        return iter(self._classes)

    def __len__(self) -> int:
        return len(self._classes)

    def register(self, cls: type[VoiceActivity]) -> type[VoiceActivity]:
        """Class decorator: record ``cls`` under its ``id``.

        Raises:
            ValueError: No ``id``, or an id already taken by another class.
        """
        if not cls.id:
            raise ValueError(f"{cls.__name__} declares no voice activity id")
        existing = self._classes.get(cls.id)
        if existing is not None and existing is not cls:
            raise ValueError(
                f"voice activity id {cls.id!r} already registered to {existing.__name__}"
            )
        self._classes[cls.id] = cls
        return cls

    def create(self, endpointing: Endpointing) -> VoiceActivity:
        """The activity ``endpointing`` asks for, else Standard (unknown, or unavailable)."""
        wanted = endpointing.noise.mode
        cls = self._classes.get(wanted)
        if cls is None:
            cls = self._classes[STANDARD]
        elif why := cls.unavailable():
            logger.info(
                "speech_input: %s listening unavailable (%s): standard", wanted, why
            )
            cls = self._classes[STANDARD]
        return cls.build(endpointing)

    def unavailable(self) -> dict[str, str]:
        """``{id: why}`` of the activities that cannot run here now (the setting greys them)."""
        return {
            aid: why for aid, cls in self._classes.items() if (why := cls.unavailable())
        }


#: Every voice activity of this build.
ACTIVITIES = VoiceActivities()
register_activity = ACTIVITIES.register
