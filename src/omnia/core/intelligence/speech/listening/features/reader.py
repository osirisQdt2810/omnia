"""Raw microphone audio as the features each frame is judged on (pure, stdlib only).

:class:`FrameReader` cuts the stream into frames (:class:`~.frames.PcmFrames`) and reads, per
frame, only what the listen's voice activity asks for: always the level
(:class:`~.levels.FrameLevels`, the same reading the energy detector has always used), the
spectral shape (:class:`~.spectrum.Spectrum`) when it judges the sound's colour, and the
samples themselves when a model judges them. A listen that needs only levels costs exactly
what it always did.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from omnia.core.intelligence.speech.audio.pcm_format import PcmFormat
from omnia.core.intelligence.speech.listening.features.frames import (
    FRAME_MS,
    PcmFrames,
)
from omnia.core.intelligence.speech.listening.features.levels import FrameLevels
from omnia.core.intelligence.speech.listening.features.spectrum import (
    SpectralShape,
    Spectrum,
)


@dataclass(frozen=True)
class FrameFeatures:
    """What one frame is judged on.

    Attributes:
        level_db: Its RMS level, in dBFS.
        shape: Its spectral shape, when the listen reads it.
        samples: Its samples as one channel (-1..1), when the listen reads them.
        sample_rate: The rate of :attr:`samples`, in Hz (0 without them).
    """

    level_db: float
    shape: Optional[SpectralShape] = None
    samples: tuple[float, ...] = ()
    sample_rate: int = 0


class FrameReader:
    """Reads a stream's frames as :class:`FrameFeatures`.

    Args:
        pcm: The stream's format.
        spectrum: Whether each frame's spectral shape is read.
        samples: Whether each frame's samples are kept.
        frame_ms: How long each frame is.
    """

    def __init__(
        self,
        pcm: PcmFormat,
        *,
        spectrum: bool = False,
        samples: bool = False,
        frame_ms: int = FRAME_MS,
    ) -> None:
        self._frames = PcmFrames(pcm, frame_ms)
        self._levels = FrameLevels(pcm, frame_ms)
        self._spectrum = Spectrum(pcm.sample_rate, frame_ms) if spectrum else None
        self._samples = samples

    @property
    def frame_ms(self) -> int:
        """How long each frame is."""
        return self._frames.frame_ms

    def feed(self, chunk: bytes) -> list[FrameFeatures]:
        """The features of every frame ``chunk`` completes, oldest first."""
        return [self._read(frame) for frame in self._frames.feed(chunk)]

    def _read(self, frame: bytes) -> FrameFeatures:
        level = self._levels.level_db(frame)
        if self._spectrum is None and not self._samples:
            return FrameFeatures(level)
        mono = self._frames.mono(frame)
        shape = self._spectrum.shape(mono) if self._spectrum is not None else None
        if not self._samples:
            return FrameFeatures(level, shape)
        rate = self._frames.pcm.sample_rate
        return FrameFeatures(level, shape, tuple(mono), rate)
