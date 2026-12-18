"""Audio utilities shared by features: stdlib-only PCM handling, no binary dependency.

The add-on can only vendor pure-Python code, so anything that touches samples has to be built
on :mod:`wave`/:mod:`struct`/:mod:`math`. This package is that toolbox. Like every core seam
it must stay free of ``aqt``/``anki`` imports (and of ``omnia.plugins``) so it unit-tests
headless.

Modules:

- ``devices``: This computer's microphones, by name, through Qt's media devices.
- ``live_input``: A microphone as a live stream of raw PCM chunks, through Qt's audio input.
- ``pcm_format``: The shape of raw PCM audio as a capture device delivers it (pure, stdlib
  only).
- ``recorder``: The microphone, through Anki's OWN recorder — no new native dependency.
- ``wav``: 16-bit PCM WAV toolkit built on nothing but ``wave``/``struct``/``math``.
"""

from __future__ import annotations

from omnia.core.intelligence.speech.audio.pcm_format import PcmFormat
from omnia.core.intelligence.speech.audio.wav import (
    SAMPLE_WIDTH,
    WavClip,
    WavFormatError,
)

__all__ = [
    "SAMPLE_WIDTH",
    "PcmFormat",
    "WavClip",
    "WavFormatError",
]
