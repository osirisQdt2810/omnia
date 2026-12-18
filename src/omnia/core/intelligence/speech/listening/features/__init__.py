"""What each frame of microphone audio is judged on: its level, its spectrum (pure).

The second stage of a listen, after capture (:mod:`omnia.core.intelligence.speech.audio`): the
stream is cut into 20 ms frames, and each frame is read as the numbers the later stages judge
it by.

* :mod:`.frames` — :class:`PcmFrames`, chunks cut into whole frames, samples decoded.
* :mod:`.levels` — :class:`FrameLevels`, one dBFS level per frame (the energy detector's input).
* :mod:`.spectrum` — :class:`Spectrum`, the voice-band ratio and spectral flatness of a frame.
* :mod:`.reader` — :class:`FrameReader`, the :class:`FrameFeatures` a listen asks for, per frame.

Modules:

- ``frames``: Raw microphone audio cut into short frames, each frame's samples decoded.
- ``levels``: Raw microphone audio as one loudness reading per short frame.
- ``reader``: Raw microphone audio as the features each frame is judged on.
- ``spectrum``: The shape of one frame's spectrum: how voice-like its sound is.

Pure: stdlib only, no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

from omnia.core.intelligence.speech.listening.features.frames import (
    FRAME_MS,
    PcmFrames,
)
from omnia.core.intelligence.speech.listening.features.levels import (
    SILENCE_DB,
    FrameLevels,
)
from omnia.core.intelligence.speech.listening.features.reader import (
    FrameFeatures,
    FrameReader,
)
from omnia.core.intelligence.speech.listening.features.spectrum import (
    SILENT_SHAPE,
    VOICE_HIGH_HZ,
    VOICE_LOW_HZ,
    SpectralShape,
    Spectrum,
)

__all__ = [
    "FRAME_MS",
    "SILENCE_DB",
    "SILENT_SHAPE",
    "VOICE_HIGH_HZ",
    "VOICE_LOW_HZ",
    "FrameFeatures",
    "FrameLevels",
    "FrameReader",
    "PcmFrames",
    "SpectralShape",
    "Spectrum",
]
