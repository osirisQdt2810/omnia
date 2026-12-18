"""Robust noise handling: loud enough, voice-coloured and moving, or it is noise (pure).

:class:`VoiceScore` passes a frame as voice only when every cue agrees:

1. the energy gate of Standard (:class:`~..standard.EnergyGate`, the learner's Sensitivity),
   over a floor that keeps learning the room during the answer
   (:attr:`~..activity.VoiceActivity.learns_floor_during_speech`);
2. its spectrum is voice-like, averaged over the last :data:`SHAPE_FRAMES` frames: not too flat,
   enough of it in the voice band (:class:`~.strictness.Strictness`);
3. its level is not steady: it has moved more than the strictness's ``steady_db`` over the last
   ``steady_ms``.

So speech followed by a continuous hiss ends after the end-of-speech silence (the hiss is flat
and spread), and one followed by a hum after the steadiness window plus that silence; both stay
open until the maximum with Standard. A frame fed without a spectrum is judged on the level cues
alone.
"""

from __future__ import annotations

from collections import deque

from omnia.core.intelligence.speech.listening.activity.activity import VoiceActivity
from omnia.core.intelligence.speech.listening.activity.registry import (
    register_activity,
)
from omnia.core.intelligence.speech.listening.activity.robust.strictness import (
    Strictness,
)
from omnia.core.intelligence.speech.listening.activity.standard import EnergyGate
from omnia.core.intelligence.speech.listening.endpointing import ROBUST, Endpointing
from omnia.core.intelligence.speech.listening.features import FRAME_MS, FrameFeatures
from omnia.core.language.i18n import Text

#: How many frames the spectral cues are averaged over (100 ms): one frame of a noise scatters.
SHAPE_FRAMES = 5


@register_activity
class VoiceScore(VoiceActivity):
    """Voice is loud, voice-coloured and moving (see the module docstring).

    Args:
        gate: The energy gate (the Sensitivity's levels).
        strictness: The limits of the other cues.
        frame_ms: How long each frame is.
    """

    id = ROBUST
    label = Text("Robust", "Chống ồn")
    needs_spectrum = True
    learns_floor_during_speech = True

    def __init__(
        self, gate: EnergyGate, strictness: Strictness, frame_ms: int = FRAME_MS
    ) -> None:
        self._gate = gate
        self._limits = strictness
        self._flatness: deque[float] = deque(maxlen=SHAPE_FRAMES)
        self._ratios: deque[float] = deque(maxlen=SHAPE_FRAMES)
        self._levels: deque[float] = deque(
            maxlen=max(1, strictness.steady_ms // frame_ms)
        )

    @classmethod
    def build(cls, endpointing: Endpointing) -> VoiceScore:
        return cls(
            EnergyGate.build(endpointing), Strictness.of(endpointing.noise.strictness)
        )

    def start_db(self, floor_db: float) -> float:
        return self._gate.start_db(floor_db)

    def voiced(self, frame: FrameFeatures, floor_db: float, *, holding: bool) -> bool:
        self._levels.append(frame.level_db)
        if frame.shape is not None:
            self._flatness.append(frame.shape.flatness)
            self._ratios.append(frame.shape.voice_ratio)
        if not self._gate.voiced(frame, floor_db, holding=holding):
            return False
        return self._voice_coloured() and not self._steady()

    def _voice_coloured(self) -> bool:
        """Whether the recent spectrum is a voice's: uneven, and inside the voice band."""
        if not self._flatness:
            return True
        flatness = sum(self._flatness) / len(self._flatness)
        ratio = sum(self._ratios) / len(self._ratios)
        limits = self._limits
        return flatness <= limits.max_flatness and ratio >= limits.min_voice_ratio

    def _steady(self) -> bool:
        """Whether the level has held still for the whole steadiness window."""
        levels = self._levels
        if len(levels) < (levels.maxlen or 1):
            return False
        return max(levels) - min(levels) <= self._limits.steady_db
