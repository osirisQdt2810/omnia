"""The ``audio`` native runtime: a codec for the formats the stdlib cannot open (ADR-005).

- ``transcoder``: :class:`AudioCodecRuntime` and its ``SPEC``, decoding and encoding through PyAV in
  the managed venv;
- ``cli``: the transcoder script the venv's own python runs, by file path, so it stays beside
  ``transcoder``;
- ``film``: the same codec on films: what one holds, its sound, clips cut from it.

On the user-tool surface (ADR-078): a tool imports the codec from this package.
"""

from omnia.core.system.native_runtimes.audio_codec.transcoder import (
    SPEC,
    AudioCodecRuntime,
)

__all__ = ["SPEC", "AudioCodecRuntime"]
