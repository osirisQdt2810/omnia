"""A spoken take made small before it is uploaded to a speech model (pure).

On a slow or lossy link the upload of a take, not the model, is what the learner waits for.
:class:`TakeUpload` sends the same speech as mono 16 kHz FLAC with the silence around it cut off,
and :class:`PreparedTake` puts the server's timings back in the take's own time.

Modules:

- ``take``: :class:`TakeUpload` and :class:`PreparedTake`, what is sent and how its
  answer is read back; :class:`FlacSupport`, the servers that refused FLAC this session.
- ``edges``: :class:`SpeechEdges`, where the speech of a take starts and ends.
- ``resampler``: :class:`Resampler`, 16-bit samples brought down to 16 kHz.
- ``flac``: :class:`FlacEncoder`, 16-bit mono PCM as lossless FLAC.

Pure: stdlib only, no ``aqt``/``anki`` import.
"""

from __future__ import annotations

from omnia.core.intelligence.providers.stt.upload.edges import Span, SpeechEdges
from omnia.core.intelligence.providers.stt.upload.flac import FlacEncoder
from omnia.core.intelligence.providers.stt.upload.resampler import Resampler
from omnia.core.intelligence.providers.stt.upload.take import (
    FLAC,
    REFUSALS,
    TARGET_RATE,
    WAV,
    FlacSupport,
    PreparedTake,
    TakeUpload,
)

__all__ = [
    "FLAC",
    "REFUSALS",
    "TARGET_RATE",
    "WAV",
    "FlacEncoder",
    "FlacSupport",
    "PreparedTake",
    "Resampler",
    "Span",
    "SpeechEdges",
    "TakeUpload",
]
