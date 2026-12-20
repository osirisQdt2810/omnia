"""Standard noise handling: a frame is voice when it is loud enough over the room (pure).

The energy detector every listen has always used: a sound starts a turn once it reaches the
:class:`~...endpointing.Sensitivity`'s margin above the noise floor (never below its absolute
minimum), and keeps it going while it stays above a level :data:`~...endpointing.HYSTERESIS_DB`
lower, so a word that trails off is not cut. It reads the level only, and pairs with the
Standard floor, frozen once speech may have started.
"""

from __future__ import annotations

from omnia.core.intelligence.speech.listening.activity.activity import VoiceActivity
from omnia.core.intelligence.speech.listening.activity.registry import (
    register_activity,
)
from omnia.core.intelligence.speech.listening.endpointing import (
    HYSTERESIS_DB,
    STANDARD,
    Endpointing,
    Sensitivity,
)
from omnia.core.intelligence.speech.listening.features import FrameFeatures
from omnia.core.language.i18n import Text

#: Loudness alone cannot tell a short word from a click, so Standard keeps a longer minimum
#: than Robust or Neural (ADR-122); still well under a short one-syllable word's ~150-250 ms of
#: loud voiced sound.
MIN_SPEECH_MS = 180


@register_activity
class EnergyGate(VoiceActivity):
    """Voice is loudness over the room (see the module docstring).

    Args:
        levels: The sensitivity's margin and minimum.
    """

    id = STANDARD
    label = Text("Standard", "Tiêu chuẩn")
    min_speech_ms = MIN_SPEECH_MS

    def __init__(self, levels: Sensitivity) -> None:
        self._levels = levels

    @classmethod
    def build(cls, endpointing: Endpointing) -> EnergyGate:
        return cls(endpointing.levels)

    def start_db(self, floor_db: float) -> float:
        return self._levels.start_db(floor_db)

    def voiced(self, frame: FrameFeatures, floor_db: float, *, holding: bool) -> bool:
        start = self.start_db(floor_db)
        if holding:
            return frame.level_db >= start - HYSTERESIS_DB
        return frame.level_db >= start
