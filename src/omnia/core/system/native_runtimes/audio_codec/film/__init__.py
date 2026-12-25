"""Films through the ``audio`` runtime's codec: what one holds, its sound, clips cut from it.

PyAV carries FFmpeg on every platform, so the runtime that decodes a voice reads a film too: no
second runtime, and nothing to bundle (ADR-151). Anki's own web engine plays neither H.264 nor
AAC, so a clip is written as VP9 with Opus (WebM), or as MP3 for the sound alone.

- ``cli``: the script the venv's own python runs, by file path; never imported by Anki.
- ``tool``: :class:`FilmTool`, which runs it, and what it gives back.
"""

from __future__ import annotations

from omnia.core.system.native_runtimes.audio_codec.film.tool import (
    FilmCancelledError,
    FilmClip,
    FilmInfo,
    FilmTool,
    FilmTrack,
    Picture,
    SoundLevels,
    SoundRequest,
)

__all__ = [
    "FilmCancelledError",
    "FilmClip",
    "FilmInfo",
    "FilmTool",
    "FilmTrack",
    "Picture",
    "SoundLevels",
    "SoundRequest",
]
