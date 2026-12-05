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
- ``sidecar``: The ``audio`` native runtime: a codec for the formats the stdlib cannot open
  (ADR-005).
- ``sidecar_cli``: Audio transcoder executed INSIDE the add-on-managed ``av`` sidecar venv
  (ADR-005).
- ``wav``: 16-bit PCM WAV toolkit built on nothing but ``wave``/``struct``/``math``.
"""

from __future__ import annotations

from omnia.core.audio.pcm_format import PcmFormat

# Imported for its side effect too: it registers the ``audio`` native runtime, so the Advanced
# tab lists the codec whether or not a field is configured to use it.
from omnia.core.audio.sidecar import SPEC, AudioSidecar
from omnia.core.audio.wav import SAMPLE_WIDTH, WavClip, WavFormatError

__all__ = [
    "SAMPLE_WIDTH",
    "SPEC",
    "AudioSidecar",
    "PcmFormat",
    "WavClip",
    "WavFormatError",
]
