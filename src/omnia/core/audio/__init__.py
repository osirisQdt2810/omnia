"""Audio utilities shared by features: stdlib-only PCM handling, no binary dependency.

The add-on can only vendor pure-Python code, so anything that touches samples has to be built
on :mod:`wave`/:mod:`struct`/:mod:`math`. This package is that toolbox. Like every core seam
it must stay free of ``aqt``/``anki`` imports (and of ``omnia.plugins``) so it unit-tests
headless.

Modules:

- ``live_input``: The default microphone as a live stream of raw PCM chunks, through Qt's audio
  input.
- ``pcm_format``: The shape of raw PCM audio as a capture device delivers it (pure, stdlib
  only).
- ``recorder``: The microphone, through Anki's OWN recorder — no new native dependency.
- ``wav``: 16-bit PCM WAV toolkit built on nothing but ``wave``/``struct``/``math``.
"""

from __future__ import annotations

from omnia.core.audio.pcm_format import PcmFormat
from omnia.core.audio.wav import SAMPLE_WIDTH, WavClip, WavFormatError

# Imported for its side effect too: it registers the ``audio`` native runtime, so the Advanced
# tab lists the codec whether or not a field is configured to use it.
from omnia.core.system.native_runtimes.audio_codec.transcoder import SPEC, AudioSidecar

__all__ = [
    "SAMPLE_WIDTH",
    "SPEC",
    "AudioSidecar",
    "PcmFormat",
    "WavClip",
    "WavFormatError",
]
