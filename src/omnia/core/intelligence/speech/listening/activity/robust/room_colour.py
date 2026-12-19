"""The room's own colour, so a voice is judged by what it adds to it (pure).

Robust asks whether a sound is voice-like: uneven, and inside the voice band. A far voice over a
fan is a mixture, and the mixture carries the fan's colour as well as the voice's: judged as it
is, it can look like noise at every strictness. :class:`RoomColour` learns the room's averaged
spectral flatness and voice-band ratio from the frames the noise floor learns from, and
:meth:`RoomColour.unmixed` takes the room's share out of a frame's colour by the frame's level
over the floor (its SNR): at a high SNR the frame is nearly all voice and is judged as itself;
nearer the floor, the room's colour is taken out first (ADR-117).

Both cues add in power roughly in proportion to each sound's share, so the voice's own value is
``(mixture − room share × room value) ÷ voice share``. The fan alone is no voice either way: it
stays near the floor, where the energy gate refuses it.

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

from typing import Optional

from omnia.core.intelligence.speech.listening.features import SpectralShape

#: How many room frames are simply averaged before the colour follows the room slowly.
SETTLE_FRAMES = 15
#: How fast the colour follows the room after that, per frame.
_RATE = 0.05
#: The smallest voice share a frame is unmixed with: nearer the floor the arithmetic only
#: amplifies the room's own scatter.
MIN_VOICE_SHARE = 0.5


class RoomColour:
    """The room's averaged flatness and voice-band ratio, learnt frame by frame."""

    def __init__(self) -> None:
        self._flatness: Optional[float] = None
        self._ratio = 0.0
        self._count = 0

    @property
    def known(self) -> bool:
        """Whether any room frame with a spectrum has been seen."""
        return self._flatness is not None

    def learn(self, shape: SpectralShape) -> None:
        """Take one room frame's shape: averaged at first, then followed slowly."""
        self._count += 1
        if self._flatness is None:
            self._flatness, self._ratio = shape.flatness, shape.voice_ratio
            return
        rate = 1.0 / self._count if self._count <= SETTLE_FRAMES else _RATE
        self._flatness += rate * (shape.flatness - self._flatness)
        self._ratio += rate * (shape.voice_ratio - self._ratio)

    def unmixed(
        self, flatness: float, ratio: float, snr_db: float
    ) -> tuple[float, float]:
        """The voice's own ``(flatness, ratio)`` inside a frame ``snr_db`` above the floor."""
        if self._flatness is None:
            return flatness, ratio
        share = max(MIN_VOICE_SHARE, 1.0 - 10 ** (-max(0.0, snr_db) / 10))
        room = 1.0 - share
        return (
            _unit((flatness - room * self._flatness) / share),
            _unit((ratio - room * self._ratio) / share),
        )


def _unit(value: float) -> float:
    return min(1.0, max(0.0, value))
