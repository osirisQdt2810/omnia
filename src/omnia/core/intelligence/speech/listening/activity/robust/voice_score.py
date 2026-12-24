"""Robust noise handling: loud enough, voice-coloured and moving, or it is noise (pure).

:class:`VoiceScore` passes a frame as voice only when every cue agrees:

1. the energy gate of Standard (:class:`~..standard.EnergyGate`, the learner's Sensitivity),
   over a floor that keeps learning the room during the answer
   (:attr:`~..activity.VoiceActivity.learns_floor_during_speech`);
2. its spectrum is voice-like, averaged over the last :data:`SHAPE_FRAMES` frames: not too flat,
   enough of it in the voice band (:class:`~.strictness.Strictness`);
3. its level is not steady: it has moved more than the strictness's ``steady_db`` over the last
   ``steady_ms``.

Both judged against the room, not in the absolute (ADR-117): the colour once the room's own
colour is taken out by the frame's level over the floor (:class:`~.room_colour.RoomColour`), and
the movement asked of it no more than :data:`STEADY_SHARE` of how far the loudest frame stood
above the floor. So a far voice over a fan, which rises only a few decibels above it and carries
its colour, still counts at High, while the fan alone stays at the floor, where the energy gate
refuses it. A frame of exact digital silence (a headset's noise gate) is left out of every cue.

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
from omnia.core.intelligence.speech.listening.activity.robust.room_colour import (
    RoomColour,
)
from omnia.core.intelligence.speech.listening.activity.robust.strictness import (
    Strictness,
)
from omnia.core.intelligence.speech.listening.activity.standard import EnergyGate
from omnia.core.intelligence.speech.listening.endpointing import ROBUST, Endpointing
from omnia.core.intelligence.speech.listening.features import (
    FRAME_MS,
    SILENCE_DB,
    FrameFeatures,
)
from omnia.core.language.i18n import Text

#: How many frames the spectral cues are averaged over (100 ms): one frame of a noise scatters.
SHAPE_FRAMES = 5
#: How much of a voice's height over the floor its level must move by, at most, before the
#: strictness's own ``steady_db``: a voice 6 dB over a fan cannot move 5 dB and stay voice.
STEADY_SHARE = 0.5
#: Robust also judges a sound's colour and steadiness, so it can trust a shorter burst than
#: Standard's loudness-only gate: a short one-syllable word's ~150-250 ms of loud voiced sound
#: still clears it (ADR-122). A Bluetooth headset that plays the card while the learner speaks
#: may pass only about 110 ms of such a word.
MIN_SPEECH_MS = 100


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
    min_speech_ms = MIN_SPEECH_MS
    lag_ms = (SHAPE_FRAMES - 1) * FRAME_MS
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
        self._recent: deque[float] = deque(maxlen=SHAPE_FRAMES)
        self._room = RoomColour()

    @classmethod
    def build(cls, endpointing: Endpointing) -> VoiceScore:
        return cls(
            EnergyGate.build(endpointing), Strictness.of(endpointing.noise.strictness)
        )

    def start_db(self, floor_db: float) -> float:
        return self._gate.start_db(floor_db)

    def voiced(self, frame: FrameFeatures, floor_db: float, *, holding: bool) -> bool:
        if frame.level_db <= SILENCE_DB:
            return False
        self._levels.append(frame.level_db)
        self._recent.append(frame.level_db)
        if frame.shape is not None:
            self._flatness.append(frame.shape.flatness)
            self._ratios.append(frame.shape.voice_ratio)
        if not self._gate.voiced(frame, floor_db, holding=holding):
            return False
        return self._voice_coloured(floor_db) and not self._steady(floor_db)

    def room(self, frame: FrameFeatures) -> None:
        if frame.shape is not None and frame.level_db > SILENCE_DB:
            self._room.learn(frame.shape)

    def _voice_coloured(self, floor_db: float) -> bool:
        """Whether the recent spectrum, the room's colour taken out, is a voice's: uneven,
        and inside the voice band."""
        if not self._flatness:
            return True
        snr_db = sum(self._recent) / len(self._recent) - floor_db
        flatness, ratio = self._room.unmixed(
            sum(self._flatness) / len(self._flatness),
            sum(self._ratios) / len(self._ratios),
            snr_db,
        )
        limits = self._limits
        return flatness <= limits.max_flatness and ratio >= limits.min_voice_ratio

    def _steady(self, floor_db: float) -> bool:
        """Whether the level has held still for the whole steadiness window: moved less than
        the strictness asks, or than a sound that high over the floor can move."""
        levels = self._levels
        if len(levels) < (levels.maxlen or 1):
            return False
        loudest = max(levels)
        moves = min(self._limits.steady_db, STEADY_SHARE * (loudest - floor_db))
        return loudest - min(levels) <= moves
